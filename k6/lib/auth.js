import http from 'k6/http';
import { check } from 'k6';
import { BASE_URL } from './config.js';

// OrangeHRM's login form is server-rendered with a CSRF token embedded as a
// Vue component prop -- e.g. `:token="&quot;abc.def.ghi&quot;"` -- not a
// plain <input name="_token">, so it has to be pulled out of the raw HTML.
// Confirmed live: a bare POST without first GETting this page and
// extracting the token is rejected. k6's http module keeps a per-VU cookie
// jar automatically, so the session cookie set on this GET carries through
// to the POST below with no extra wiring.
const TOKEN_PATTERN = /:token="&quot;([^&]+)&quot;"/;

export function login(username, password) {
  const loginPage = http.get(`${BASE_URL}/web/index.php/auth/login`);
  const match = loginPage.body.match(TOKEN_PATTERN);
  const token = match ? match[1] : null;
  check(token, { 'csrf token extracted from login page': (t) => t !== null });

  // Confirmed live: a successful login responds 302 with
  // Location: .../dashboard/index. redirects: 0 so that status/location
  // can be asserted directly instead of following through to whatever the
  // dashboard page itself returns.
  const res = http.post(
    `${BASE_URL}/web/index.php/auth/validate`,
    { _token: token, username, password },
    { redirects: 0 }
  );
  return res;
}

export function isLoginSuccessful(res) {
  return res.status === 302 && (res.headers['Location'] || '').includes('/dashboard/');
}
