// Slideshow variables
let slideIndex = 1;
let introSlideIndex = 1;

// Initialize slideshow after DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing slideshows...');
    const introSlides = document.getElementsByClassName("intro-slide");
    console.log('Found', introSlides.length, 'intro slides');
    showSlides(slideIndex);
    showIntroSlides(introSlideIndex);
    
    // Auto-advance intro slides every 7 seconds
    setInterval(() => {
        changeIntroSlide(1);
    }, 7000);
});

/*
// Initialize immediately if DOM is already loaded (script at bottom)
// Removed to prevent duplicate initialization and flicker
if (document.readyState === 'loading') {
    // DOM not yet loaded, wait for DOMContentLoaded
} else {
    // DOM already loaded, initialize now
    showSlides(slideIndex);
    showIntroSlides(introSlideIndex);
}
*/

// Next/previous controls
function changeSlide(n) {
    showSlides(slideIndex += n);
}

// Thumbnail image controls
function currentSlide(n) {
    showSlides(slideIndex = n);
}

function showSlides(n) {
    let i;
    let slides = document.getElementsByClassName("slide");
    let dots = document.getElementsByClassName("dot");
    if (n > slides.length) {slideIndex = 1}
    if (n < 1) {slideIndex = slides.length}
    for (i = 0; i < slides.length; i++) {
        slides[i].style.display = "none";
    }
    for (i = 0; i < dots.length; i++) {
        dots[i].className = dots[i].className.replace(" active", "");
    }
    slides[slideIndex-1].style.display = "block";
    dots[slideIndex-1].className += " active";
}

// Auto slideshow
setInterval(() => {
    changeSlide(1);
}, 5000); // Change slide every 5 seconds



// Next/previous controls for intro
function changeIntroSlide(n) {
    showIntroSlides(introSlideIndex += n);
}

// Thumbnail image controls for intro
function currentIntroSlide(n) {
    showIntroSlides(introSlideIndex = n);
}

function showIntroSlides(n) {
    let i;
    let slides = document.getElementsByClassName("intro-slide");
    let dots = document.getElementsByClassName("intro-dot");
    let contentItems = document.getElementsByClassName("intro-content-item");
    
    if (slides.length === 0) return; // No slides found
    
    if (n > slides.length) {introSlideIndex = 1}
    if (n < 1) {introSlideIndex = slides.length}
    
    for (i = 0; i < slides.length; i++) {
        slides[i].classList.remove("active");
    }
    for (i = 0; i < dots.length; i++) {
        dots[i].className = dots[i].className.replace(" active", "");
    }
    for (i = 0; i < contentItems.length; i++) {
        contentItems[i].classList.remove("active");
    }
    
    slides[introSlideIndex-1].classList.add("active");
    dots[introSlideIndex-1].className += " active";
    if (contentItems.length > 0) {
        contentItems[introSlideIndex-1].classList.add("active");
    }
}

// Auto slideshow for intro
setInterval(() => {
    changeIntroSlide(1);
}, 7000); // Change intro slide every 7 seconds
