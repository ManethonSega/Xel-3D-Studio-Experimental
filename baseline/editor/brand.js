// The same artwork is used by the package, workspace, Studio and replay.
import mark from '../xel-3d-studio/assets/xel.svg';
import editorNotices from '../build/EDITOR-LICENSES.txt';
import goNotices from '../xel-3d-studio/GO-LICENSE.txt';
import manifest from '../xel-3d-studio/plugin.json';

const dialog = document.getElementById('xelAbout');
const licenses = dialog.querySelector('details');
const name = manifest.extensions['com.openai'].interface.displayName;
dialog.querySelector('h2').textContent = name;
dialog.querySelector('small').textContent = 'Mechanical Design · v' + manifest.version;
dialog.querySelector('button').onclick = () => dialog.close();
licenses.ontoggle = () => {
  const box = licenses.querySelector('pre');
  if (licenses.open && !box.textContent) {
    box.textContent = editorNotices + '\n\nGo runtime\n\n' + goNotices;
  }
};

export function brand(root) {
  const button = root.querySelector('[data-about]');
  root.querySelectorAll('[data-xel-mark]').forEach((slot) => {
    slot.innerHTML = mark;
  });
  root.querySelector('[data-xel-name]').textContent = name;
  button.setAttribute('aria-haspopup', 'dialog');
  button.onclick = () => {
    licenses.open = false;
    dialog.showModal();
    dialog.scrollTop = 0;
  };
}
brand(document);
