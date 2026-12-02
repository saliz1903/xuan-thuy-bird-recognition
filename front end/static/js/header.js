// Header scroll behavior - hide on scroll down, show on scroll up
let lastScrollTop = 0;
let scrollThreshold = 100;

window.addEventListener('scroll', function() {
    const header = document.querySelector('header');
    if (!header) return;
    
    const currentScroll = window.pageYOffset || document.documentElement.scrollTop;
    
    if (currentScroll <= scrollThreshold) {
        header.classList.remove('header-hidden');
        lastScrollTop = currentScroll;
        return;
    }
    
    if (currentScroll > lastScrollTop && currentScroll > scrollThreshold) {
        header.classList.add('header-hidden');
    } else if (currentScroll < lastScrollTop) {
        header.classList.remove('header-hidden');
    }
    
    lastScrollTop = currentScroll <= 0 ? 0 : currentScroll;
}, false);
