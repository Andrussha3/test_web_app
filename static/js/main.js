document.addEventListener('submit', function (event) {
  var form = event.target;
  if (form.hasAttribute('data-confirm')) {
    var message = form.getAttribute('data-confirm');
    if (!window.confirm(message)) {
      event.preventDefault();
    }
  }
});
