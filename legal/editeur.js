// Coordonnées de l'éditeur de MTB Explorer, reprises par toutes les pages publiques
// (confidentialité, suppression de compte, assistance).
// À COMPLÉTER par seb : tant qu'un champ est vide, les pages affichent « [à compléter] ».
// Doit rester identique à EDITOR dans src/legal.js de l'appli.
window.EDITEUR = {
  nom: 'Sébastien de Barberin', // prénom et nom, ou nom de l'association
  email: '',  // adresse de contact publique (questions, demandes RGPD, suppression)
  ville: '',  // facultatif
};
(function () {
  var E = window.EDITEUR, TODO = '[à compléter]';
  function fill() {
    document.querySelectorAll('[data-ed]').forEach(function (el) {
      var k = el.getAttribute('data-ed'), v = (E[k] || '').trim();
      if (k === 'email' && v) { el.innerHTML = '<a href="mailto:' + v + '">' + v + '</a>'; }
      else if (v) { el.textContent = (k === 'ville' ? ', ' : '') + v; }
      else if (k !== 'ville') { el.textContent = TODO; el.className += ' todo'; }
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fill); else fill();
})();
