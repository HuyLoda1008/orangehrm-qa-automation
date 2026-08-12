import { check, sleep } from 'k6';
import { login, isLoginSuccessful } from './lib/auth.js';

// Deliberately light load: this is a shared public demo instance other
// people's tests and manual QA practice also hit, not a dedicated
// perf-test environment -- see README "K6 performance tests".
export const options = {
  scenarios: {
    login_load: {
      executor: 'constant-vus',
      vus: 5,
      duration: '30s',
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<2000'],
    http_req_failed: ['rate<0.01'],
    checks: ['rate>0.98'],
  },
};

export default function () {
  const res = login('Admin', 'admin123');
  check(res, {
    'login succeeded (302 to dashboard)': (r) => isLoginSuccessful(r),
  });
  sleep(1);
}
