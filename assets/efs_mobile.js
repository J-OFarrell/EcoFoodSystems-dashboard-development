// Phone layout: slide-in sidebar on inner pages.
// The "Menu" button and backdrop only show under 768px (see .efs-mobile-* in style.css).
(function () {
    function setOpen(open) {
        document.body.classList.toggle('efs-menu-open', open);
    }
    document.addEventListener('click', function (e) {
        if (e.target.closest('.efs-mobile-menu-btn')) { setOpen(true); return; }
        if (e.target.closest('.efs-mobile-backdrop')) { setOpen(false); return; }
        // Picking an indicator or going Home from the menu should close it.
        if (document.body.classList.contains('efs-menu-open') &&
            e.target.closest('.efs-side-wrap .dash-sidebar-subtab-btn, .efs-side-wrap .dash-sidebar-home-wrap, .efs-side-wrap a')) {
            setOpen(false);
        }
    });
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') setOpen(false);
    });
})();
