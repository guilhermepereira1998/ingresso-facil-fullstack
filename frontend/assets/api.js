'use strict';
// Camada de serviços: único lugar que fala com a API e guarda o token.
const Api = (() => {
  const base = String(window.INGRESSO_API_BASE || '').replace(/\/$/, '');
  const KEY = 'ingresso_token';
  const token = () => sessionStorage.getItem(KEY);
  const clear = () => sessionStorage.removeItem(KEY);

  function fail(message, status) {
    const error = new Error(message);
    error.status = status;
    return error;
  }

  function detailText(detail, status) {
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return 'Confira os dados informados: ' + detail.map(d => `${(d.loc || []).slice(-1)[0] || 'campo'}: ${d.msg}`).join('; ');
    if (status === 403) return 'Acesso negado.';
    return 'Não foi possível concluir a operação.';
  }

  async function request(path, method = 'GET', data) {
    const open = path === '/auth/login' || path === '/auth/criar_conta';
    const sent = open ? null : token();
    const headers = {};
    if (data) headers['Content-Type'] = 'application/json';
    if (sent) headers.Authorization = 'Bearer ' + sent;
    // Em escritas não há repetição automática: a operação pode ter sido concluída.
    const offline = method === 'GET'
      ? 'Não foi possível conectar à API. Verifique se o servidor está ligado.'
      : 'Sem resposta do servidor. Atualize e confira antes de repetir a operação.';
    let response, text;
    try {
      response = await fetch(base + path, { method, headers, body: data ? JSON.stringify(data) : undefined, cache: 'no-store', signal: AbortSignal.timeout(15000) });
      text = await response.text();
    } catch {
      throw fail(offline, 0);
    }
    let result = null;
    if (text) {
      try { result = JSON.parse(text); } catch { result = undefined; }
    }
    // Só encerra a sessão se o token recusado ainda for o atual.
    if (response.status === 401 && sent && token() === sent) {
      clear();
      window.dispatchEvent(new CustomEvent('ingresso:session-expired'));
      throw fail('Sua sessão expirou. Entre novamente.', 401);
    }
    if (!response.ok) throw fail(detailText(result?.detail, response.status), response.status);
    if (result === undefined) throw fail('A API retornou uma resposta inválida.', response.status);
    return result;
  }

  return { request, clear, hasToken: () => !!token(), setToken: value => sessionStorage.setItem(KEY, value) };
})();
