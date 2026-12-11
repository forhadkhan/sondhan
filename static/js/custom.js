(function ($) {
    "use strict"; // Start of use strict

    $(".btn_builder_template").on("click", function (e) {
        e.preventDefault();
        let id = $(this).data('id');
        console.log(id)
        $('#template_id_builder').val(id);
    });

})(jQuery); // End of use strict
// Hide the sticky navbar while scrolling down; reveal it on scroll up.
// Never hides while a menu/dropdown is open or keyboard focus is inside the header.
(function () {
    var header = document.querySelector(".site-header");
    if (!header) return;
    var lastY = window.scrollY || 0;
    var threshold = 8;
    function setHidden(hidden) {
        header.classList.toggle("site-header--hidden", hidden);
    }
    window.addEventListener("scroll", function () {
        var y = window.scrollY || 0;
        var menuOpen = document.querySelector(".navbar-collapse.show, .dropdown-menu.show");
        var togglerExpanded = false;
        var toggler = header.querySelector(".navbar-toggler");
        if (toggler) togglerExpanded = toggler.getAttribute("aria-expanded") === "true";
        var focusInside = header.contains(document.activeElement);
        if (y <= 80 || menuOpen || togglerExpanded || focusInside) {
            setHidden(false);
        } else if (y > lastY + threshold && y > 120) {
            setHidden(true);
        } else if (y < lastY - threshold) {
            setHidden(false);
        }
        lastY = y;
    }, { passive: true });
})();
