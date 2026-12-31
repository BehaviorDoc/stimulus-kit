// Shared scores (sync/README.md). Both are web app links of the same Apps Script project, owned by the organization:
//   signIn: the deployment only the organization's own Google accounts can open
//   api:    the deployment the kit talks to; it answers only devices that signed in
// While either is empty, the kit keeps everything on the device and shows nothing about sharing.
window.STIMKIT_SYNC = {
  signIn: 'https://script.google.com/a/macros/actaba.com/s/AKfycbxJX4yE7AzY41UOyXxJifzYYCjzBPqns1jbr0B3YlmvOWRY63UhvuNQBJJ8qJwKcgjN/exec',
  api: 'https://script.google.com/macros/s/AKfycbw1njx6YBIDYbe39UXQ_rtjv3TDrgArckny9N6GA-0SpTunft3LDK4_x6mSWReJzx3XJw/exec',
};
