import http from 'k6/http';
import { check, sleep } from 'k6';
import { login, isLoginSuccessful } from './lib/auth.js';
import { BASE_URL } from './lib/config.js';

// Same uniqueness principle as utils/data_generator.py on the Python side:
// this is a shared, non-reset public instance, so every created record
// must be provably unique. __VU/__ITER + a random suffix keeps concurrent
// VUs from colliding with each other or with the Python suite's own runs.
function uniqueSuffix() {
  return `${__VU}${__ITER}${Math.random().toString(16).slice(2, 8)}`;
}

export const options = {
  scenarios: {
    create_employee_load: {
      executor: 'constant-vus',
      vus: 3,
      duration: '30s',
    },
  },
  thresholds: {
    // Write path -- expect slower than plain login.
    http_req_duration: ['p(95)<2500'],
    http_req_failed: ['rate<0.02'],
    checks: ['rate>0.98'],
  },
};

export default function () {
  const loginRes = login('Admin', 'admin123');
  check(loginRes, { 'login succeeded before create attempt': (r) => isLoginSuccessful(r) });

  const tag = uniqueSuffix();
  const createRes = http.post(
    `${BASE_URL}/web/index.php/api/v2/pim/employees`,
    { firstName: `K6Perf${tag}`, middleName: '', lastName: `Load${tag}` },
    { headers: { 'X-Requested-With': 'XMLHttpRequest' } }
  );

  const created = check(createRes, {
    'employee created (200)': (r) => r.status === 200,
    'response has empNumber': (r) => {
      try {
        return typeof JSON.parse(r.body).data.empNumber === 'number';
      } catch (e) {
        return false;
      }
    },
  });

  // Best-effort cleanup so perf runs don't accumulate data on the shared
  // instance -- not part of the timed/thresholded metrics.
  if (created) {
    const empNumber = JSON.parse(createRes.body).data.empNumber;
    http.del(
      `${BASE_URL}/web/index.php/api/v2/pim/employees`,
      JSON.stringify({ ids: [String(empNumber)] }),
      { headers: { 'X-Requested-With': 'XMLHttpRequest', 'Content-Type': 'application/json' } }
    );
  }

  sleep(1);
}
