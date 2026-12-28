/**
 * Fait tenir un tableau dans la largeur de l'écran, traduction comprise (styles dans app.css) :
 * « serre » (les icônes 🔊 disparaissent, on touche le mot), puis « empile » (une petite carte par ligne).
 */
export function fitTable(node: HTMLElement) {
  let width = -1;
  const tooWide = () => node.scrollWidth > node.clientWidth;
  function fit() {
    node.classList.remove('serre', 'empile');
    if (!tooWide()) return;
    node.classList.add('serre');
    if (!tooWide()) return;
    node.classList.replace('serre', 'empile');
  }
  const observer = new ResizeObserver(() => {
    if (node.clientWidth === width) return; // la hauteur seule a changé
    width = node.clientWidth;
    fit();
  });
  observer.observe(node);
  document.fonts?.ready.then(fit); // les largeurs changent quand la police arrive
  return { destroy: () => observer.disconnect() };
}
