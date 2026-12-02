(() => {
    const authModal = document.getElementById('auth-modal');
    const authClose = document.getElementById('auth-close');
    const loginTab = document.getElementById('login-tab');
    const registerTab = document.getElementById('register-tab');
    const loginContent = document.getElementById('login-content');
    const registerContent = document.getElementById('register-content');
    const errorBox = document.getElementById('auth-modal-error');

    const nextInputLogin = document.getElementById('authNextLogin');
    const nextInputRegister = document.getElementById('authNextRegister');

    const loginPwd = document.getElementById('homeLoginPassword');
    const loginToggle = document.getElementById('homeLoginTogglePassword');

    const regPwd = document.getElementById('homeRegisterPassword');
    const regPwdConfirm = document.getElementById('homeRegisterPasswordConfirm');
    const regToggle = document.getElementById('homeRegisterTogglePassword');
    const regMatchStatus = document.getElementById('homeRegisterPasswordMatchStatus');
    const regForm = document.getElementById('register-form');

    if (!authModal || !loginTab || !registerTab || !loginContent || !registerContent) {
        return;
    }

    const showError = (message) => {
        if (!errorBox) return;
        if (!message) {
            errorBox.style.display = 'none';
            errorBox.textContent = '';
            return;
        }
        errorBox.textContent = message;
        errorBox.style.display = 'block';
    };

    const buildCleanNext = () => {
        try {
            const params = new URLSearchParams(window.location.search);
            params.delete('auth');
            params.delete('error');
            params.delete('registered');
            params.delete('next');
            const rest = params.toString();
            return `${window.location.pathname}${rest ? `?${rest}` : ''}`;
        } catch {
            return `${window.location.pathname}`;
        }
    };

    const openAuthModal = (mode = 'login', message = null) => {
        const nextValue = buildCleanNext();
        if (nextInputLogin) nextInputLogin.value = nextValue;
        if (nextInputRegister) nextInputRegister.value = nextValue;

        authModal.style.display = 'block';
        showError(message);

        if (mode === 'register') {
            registerTab.classList.add('active');
            loginTab.classList.remove('active');
            registerContent.style.display = 'block';
            loginContent.style.display = 'none';
        } else {
            loginTab.classList.add('active');
            registerTab.classList.remove('active');
            loginContent.style.display = 'block';
            registerContent.style.display = 'none';
        }
    };

    const closeAuthModal = () => {
        authModal.style.display = 'none';
        showError(null);
    };

    window.openAuthModal = openAuthModal;
    window.closeAuthModal = closeAuthModal;

    // Tab switching
    loginTab.addEventListener('click', () => openAuthModal('login'));
    registerTab.addEventListener('click', () => openAuthModal('register'));

    // Close handlers
    if (authClose) {
        authClose.addEventListener('click', closeAuthModal);
    }

    window.addEventListener('click', (e) => {
        if (e.target === authModal) closeAuthModal();
    });

    // Intercept explicit login/register links (avoid hijacking logout)
    const loginLinks = Array.from(document.querySelectorAll('a[href="/auth/login"]'));
    const registerLinks = Array.from(document.querySelectorAll('a[href="/auth/register"]'));

    loginLinks.forEach((a) => {
        a.addEventListener('click', (e) => {
            e.preventDefault();
            openAuthModal('login');
        });
    });

    registerLinks.forEach((a) => {
        a.addEventListener('click', (e) => {
            e.preventDefault();
            openAuthModal('register');
        });
    });

    // Social login/register placeholders (hooks for future OAuth integration)
    const socialButtons = Array.from(document.querySelectorAll('#auth-modal .btn-social'));
    socialButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
            const provider = btn.getAttribute('data-provider') || '';
            const mode = btn.getAttribute('data-auth-mode') || '';
            const label = (btn.textContent || '').trim();
            // Future: implement OAuth redirect/popup then POST to /auth/login/oauth or /auth/register/oauth.
            showError(`${label} (stub: ${mode || 'auth'}:${provider || 'provider'})`);
        });
    });

    // Password visibility toggles
    if (loginPwd && loginToggle) {
        loginToggle.addEventListener('change', () => {
            loginPwd.type = loginToggle.checked ? 'text' : 'password';
        });
    }

    if (regPwd && regPwdConfirm && regToggle) {
        regToggle.addEventListener('change', () => {
            const t = regToggle.checked ? 'text' : 'password';
            regPwd.type = t;
            regPwdConfirm.type = t;
        });
    }

    const validateRegisterMatch = () => {
        if (!regPwd || !regPwdConfirm || !regMatchStatus) return true;
        const p1 = regPwd.value || '';
        const p2 = regPwdConfirm.value || '';
        if (!p1 && !p2) {
            regMatchStatus.textContent = '';
            return true;
        }
        if (p1 === p2) {
            regMatchStatus.textContent = 'Mật khẩu khớp';
            regMatchStatus.style.color = '#2f855a';
            return true;
        }
        regMatchStatus.textContent = 'Mật khẩu xác nhận không khớp';
        regMatchStatus.style.color = '#c53030';
        return false;
    };

    regPwd?.addEventListener('input', validateRegisterMatch);
    regPwdConfirm?.addEventListener('input', validateRegisterMatch);

    if (regForm) {
        regForm.addEventListener('submit', (e) => {
            if (!validateRegisterMatch()) {
                e.preventDefault();
                regPwdConfirm?.focus();
            }
        });
    }

    // Auto-open based on URL params
    try {
        const params = new URLSearchParams(window.location.search);
        const auth = params.get('auth');
        const error = params.get('error');

        if (auth === 'login' || auth === 'register') {
            openAuthModal(auth, error);
        } else if (error) {
            // Backwards compat: if only error is present, assume login.
            openAuthModal('login', error);
        }

        if (auth || error) {
            params.delete('auth');
            params.delete('error');
            const rest = params.toString();
            const nextUrl = `${window.location.pathname}${rest ? `?${rest}` : ''}${window.location.hash || ''}`;
            window.history.replaceState(null, '', nextUrl);
        }
    } catch {
        // ignore
    }
})();
