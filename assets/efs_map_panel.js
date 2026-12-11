// Map pages: hide / show the floating controls panel (.efs-map-page in style.css).
// Plain click delegation, so it works for layouts that Dash renders later.
document.addEventListener('click', function (e) {
    var btn = e.target.closest('.efs-map-panel-toggle, .efs-map-panel-open');
    if (!btn) return;
    var page = btn.closest('.efs-map-page');
    if (page) page.classList.toggle('efs-map-panel-collapsed');
});
