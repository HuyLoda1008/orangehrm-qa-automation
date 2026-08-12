// Same demo instance the Python suite targets by default. Overridable via
// K6_BASE_URL for parity with the Python side's TEST_ENV/ORANGEHRM_BASE_URL
// switch, even though only one real environment currently exists.
export const BASE_URL = __ENV.K6_BASE_URL || 'https://opensource-demo.orangehrmlive.com';
