// JavaScript cơ bản cho upload và modal
// NOTE: Homepage recognition now uses js/recognition_ui.js.
// Keep this legacy handler only when the shared recognition markup is NOT present.
const legacyUploadBox = document.querySelector('.upload-box');
const hasSharedRecognitionUI = !!(
    document.getElementById('upload-box') &&
    document.getElementById('file-input') &&
    document.getElementById('btn-identify')
);

if (legacyUploadBox && !hasSharedRecognitionUI) {
    const imagePreview = document.getElementById('image-preview');

    legacyUploadBox.addEventListener('click', () => {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = 'image/*';
        input.onchange = (e) => {
            const file = e.target.files[0];
            if (file && imagePreview) {
                const reader = new FileReader();
                reader.onload = (evt) => {
                    imagePreview.innerHTML = `<img src="${evt.target.result}" alt="Preview">`;
                };
                reader.readAsDataURL(file);
            }
        };
        input.click();
    });
}

const modal = document.getElementById('species-modal');
const closeModal = document.querySelector('#species-modal .close');

// Mở modal khi click vào card loài
document.querySelectorAll('.species-card').forEach(card => {
    card.addEventListener('click', () => {
        modal.style.display = 'block';
    });
});

if (closeModal && modal) {
    closeModal.addEventListener('click', () => {
        modal.style.display = 'none';
    });
}

window.addEventListener('click', (e) => {
    if (modal && e.target === modal) {
        modal.style.display = 'none';
    }
});

// Auth modal logic moved to js/auth_modal.js

// ===== ENHANCED FEATURES =====

// Smooth Scrolling
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Scroll Reveal Animation
const revealElements = document.querySelectorAll('.scroll-reveal');

const revealOnScroll = () => {
    const windowHeight = window.innerHeight;
    
    revealElements.forEach(element => {
        const elementTop = element.getBoundingClientRect().top;
        const revealPoint = 150;
        
        if (elementTop < windowHeight - revealPoint) {
            element.classList.add('active');
        }
    });
};

window.addEventListener('scroll', revealOnScroll);
revealOnScroll(); // Initial check

// Counter Animation for Stats
const counters = document.querySelectorAll('.counter');

const animateCounter = (counter) => {
    const rawTarget = counter.getAttribute('data-target');
    const target = Number(rawTarget);
    if (!Number.isFinite(target)) return;

    const suffix = counter.getAttribute('data-suffix') || '';
    const decimals = Number(counter.getAttribute('data-decimals') || 0);
    const durationMs = 800;
    const start = performance.now();

    const formatValue = (value) => {
        if (decimals > 0) return `${value.toFixed(decimals)}${suffix}`;
        return `${Math.round(value)}${suffix}`;
    };

    const tick = (now) => {
        const elapsed = now - start;
        const t = Math.min(1, elapsed / durationMs);
        const value = target * t;
        counter.textContent = formatValue(value);

        if (t < 1) {
            requestAnimationFrame(tick);
        } else {
            counter.textContent = formatValue(target);
        }
    };

    counter.textContent = formatValue(0);
    requestAnimationFrame(tick);
};

// Trigger counter animation when stats section is visible
const statsSection = document.querySelector('.stats-section');
let counterAnimated = false;

const runCountersOnce = () => {
    if (counterAnimated) return;
    if (!statsSection || !counters || counters.length === 0) return;

    // Respect reduced motion preference
    const prefersReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReducedMotion) {
        counters.forEach((counter) => {
            const rawTarget = counter.getAttribute('data-target');
            const target = Number(rawTarget);
            if (!Number.isFinite(target)) return;
            const suffix = counter.getAttribute('data-suffix') || '';
            const decimals = Number(counter.getAttribute('data-decimals') || 0);
            if (decimals > 0) counter.textContent = `${target.toFixed(decimals)}${suffix}`;
            else counter.textContent = `${Math.round(target)}${suffix}`;
        });
        counterAnimated = true;
        return;
    }

    counters.forEach(counter => animateCounter(counter));
    counterAnimated = true;
};

const checkStatsVisible = () => {
    if (counterAnimated || !statsSection) return;
    const rect = statsSection.getBoundingClientRect();
    if (rect.top < window.innerHeight && rect.bottom > 0) {
        runCountersOnce();
    }
};

// Prefer IntersectionObserver (more reliable than scroll events when using scrollable containers)
if (statsSection && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver(
        (entries) => {
            for (const entry of entries) {
                if (entry.isIntersecting) {
                    runCountersOnce();
                    observer.disconnect();
                    break;
                }
            }
        },
        { threshold: 0.25 }
    );
    observer.observe(statsSection);
} else {
    window.addEventListener('scroll', checkStatsVisible);
    window.addEventListener('resize', checkStatsVisible);
    checkStatsVisible(); // Initial check
}

// Remove preload class after page load
window.addEventListener('load', () => {
    document.body.classList.remove('preload');
});

// Add preload class on page load to prevent transition flash
document.body.classList.add('preload');

// Loading Animation for Images
const imageCards = document.querySelectorAll('.species-card img, .news-card img, .activity-card img');

imageCards.forEach(img => {
    img.addEventListener('load', () => {
        img.style.opacity = '1';
    });
    img.style.opacity = '0';
    img.style.transition = 'opacity 0.5s ease';
});

// Add hover sound effect (optional)
const buttons = document.querySelectorAll('.btn-primary, .btn-secondary');

buttons.forEach(button => {
    button.addEventListener('mouseenter', () => {
        button.style.transform = 'scale(1.05)';
    });
    
    button.addEventListener('mouseleave', () => {
        button.style.transform = 'scale(1)';
    });
});

// Parallax effect for hero section (if exists)
window.addEventListener('scroll', () => {
    const scrolled = window.pageYOffset;
    const parallaxElements = document.querySelectorAll('.intro-slide img');
    
    parallaxElements.forEach(element => {
        const speed = 0.5;
        element.style.transform = `translateY(${scrolled * speed}px)`;
    });
});

// Add ripple effect to buttons
document.querySelectorAll('.btn-ripple').forEach(button => {
    button.addEventListener('click', function(e) {
        const ripple = document.createElement('span');
        const rect = this.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const x = e.clientX - rect.left - size / 2;
        const y = e.clientY - rect.top - size / 2;
        
        ripple.style.width = ripple.style.height = size + 'px';
        ripple.style.left = x + 'px';
        ripple.style.top = y + 'px';
        ripple.classList.add('ripple-effect');
        
        this.appendChild(ripple);
        
        setTimeout(() => ripple.remove(), 600);
    });
});

// Navbar scroll effect
let lastScroll = 0;
const header = document.querySelector('header');

window.addEventListener('scroll', () => {
    const currentScroll = window.pageYOffset;
    
    if (currentScroll > lastScroll && currentScroll > 100) {
        header.style.transform = 'translateY(-100%)';
    } else {
        header.style.transform = 'translateY(0)';
    }
    
    if (currentScroll > 50) {
        header.style.boxShadow = '0 4px 20px rgba(0, 0, 0, 0.1)';
        header.style.background = 'rgba(20, 184, 166, 0.85)';
        header.style.backdropFilter = 'blur(10px)';
    } else {
        header.style.boxShadow = '';
        header.style.background = '';
        header.style.backdropFilter = '';
    }
    
    lastScroll = currentScroll;
});



console.log('✨ Enhanced animations loaded successfully!');
