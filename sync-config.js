// Shared scores (sync/README.md). Both are web app links of the same Apps Script project, owned by the organization:
//   signIn: the deployment only the organization's own Google accounts can open
//   api:    the deployment the kit talks to; it answers only devices that signed in
// While either is empty, the kit keeps everything on the device and shows nothing about sharing.
window.STIMKIT_SYNC = {
  signIn: '',
  api: '',
};
