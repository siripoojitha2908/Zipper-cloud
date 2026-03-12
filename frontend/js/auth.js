/**
 * Cloud File Zipper - Authentication Module
 * Handles login, registration, and authentication UI logic
 */

document.addEventListener('DOMContentLoaded', () => {
    // Initialize auth page functionality
    initAuthPage();
});

/**
 * Initialize authentication page
 */
function initAuthPage() {
    // Check if already logged in
    if (api.isAuthenticated()) {
        redirectToDashboard();
        return;
    }
    
    // Setup form handlers based on page
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    
    if (loginForm) {
        setupLoginForm(loginForm);
    }
    
    if (registerForm) {
        setupRegisterForm(registerForm);
    }
    
    // Setup password visibility toggles
    setupPasswordToggles();
}

/**
 * Setup login form
 */
function setupLoginForm(form) {
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const email = document.getElementById('email').value.trim();
        const password = document.getElementById('password').value;
        const rememberMe = document.getElementById('rememberMe')?.checked || false;
        const submitBtn = form.querySelector('button[type="submit"]');
        
        // Clear previous errors
        clearErrors();
        
        // Validate inputs
        let hasError = false;
        
        if (!email) {
            showFieldError('email', 'Email is required');
            hasError = true;
        } else if (!isValidEmail(email)) {
            showFieldError('email', 'Please enter a valid email');
            hasError = true;
        }
        
        if (!password) {
            showFieldError('password', 'Password is required');
            hasError = true;
        }
        
        if (hasError) return;
        
        // Show loading state
        setButtonLoading(submitBtn, true);
        
        try {
            const response = await api.login(email, password);
            
            // Show success message
            showFormAlert('success', 'Login successful! Redirecting...');
            
            // Store remember me preference
            if (rememberMe) {
                localStorage.setItem('zipper_remember_email', email);
            } else {
                localStorage.removeItem('zipper_remember_email');
            }
            
            // Redirect to dashboard
            setTimeout(() => {
                redirectToDashboard();
            }, 1000);
            
        } catch (error) {
            showFormAlert('error', error.message);
        } finally {
            setButtonLoading(submitBtn, false);
        }
    });
    
    // Pre-fill remembered email
    const rememberedEmail = localStorage.getItem('zipper_remember_email');
    if (rememberedEmail) {
        document.getElementById('email').value = rememberedEmail;
        document.getElementById('rememberMe').checked = true;
    }
}

/**
 * Setup register form
 */
function setupRegisterForm(form) {
    // Setup password strength indicator
    const passwordInput = document.getElementById('password');
    const strengthBar = document.getElementById('strengthBar');
    const strengthText = document.getElementById('strengthText');
    
    if (passwordInput) {
        passwordInput.addEventListener('input', () => {
            const result = checkPasswordStrength(passwordInput.value);
            
            strengthBar.style.width = result.strength + '%';
            strengthBar.style.background = result.color;
            strengthText.textContent = result.strength > 0 
                ? `Password strength: ${result.level}` 
                : '';
        });
    }
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const firstName = document.getElementById('firstName').value.trim();
        const lastName = document.getElementById('lastName').value.trim();
        const email = document.getElementById('email').value.trim();
        const password = document.getElementById('password').value;
        const confirmPassword = document.getElementById('confirmPassword').value;
        const acceptTerms = document.getElementById('acceptTerms')?.checked;
        const submitBtn = form.querySelector('button[type="submit"]');
        
        // Clear previous errors
        clearErrors();
        
        // Validate inputs
        let hasError = false;
        
        if (!firstName) {
            showFieldError('firstName', 'First name is required');
            hasError = true;
        }
        
        if (!lastName) {
            showFieldError('lastName', 'Last name is required');
            hasError = true;
        }
        
        if (!email) {
            showFieldError('email', 'Email is required');
            hasError = true;
        } else if (!isValidEmail(email)) {
            showFieldError('email', 'Please enter a valid email');
            hasError = true;
        }
        
        if (!password) {
            showFieldError('password', 'Password is required');
            hasError = true;
        } else {
            const passwordCheck = checkPasswordStrength(password);
            if (passwordCheck.strength < 50) {
                showFieldError('password', 'Password is too weak. ' + passwordCheck.feedback.join(', '));
                hasError = true;
            }
        }
        
        if (!confirmPassword) {
            showFieldError('confirmPassword', 'Please confirm your password');
            hasError = true;
        } else if (password !== confirmPassword) {
            showFieldError('confirmPassword', 'Passwords do not match');
            hasError = true;
        }
        
        if (!acceptTerms) {
            showFieldError('acceptTerms', 'You must accept the terms and conditions');
            hasError = true;
        }
        
        if (hasError) return;
        
        // Show loading state
        setButtonLoading(submitBtn, true);
        
        try {
            const response = await api.register({
                first_name: firstName,
                last_name: lastName,
                email: email,
                password: password
            });
            
            // Show success message
            showFormAlert('success', 'Account created successfully! Redirecting...');
            
            // Redirect to dashboard
            setTimeout(() => {
                redirectToDashboard();
            }, 1500);
            
        } catch (error) {
            showFormAlert('error', error.message);
        } finally {
            setButtonLoading(submitBtn, false);
        }
    });
}

/**
 * Setup password visibility toggles
 */
function setupPasswordToggles() {
    document.querySelectorAll('.toggle-password').forEach(btn => {
        btn.addEventListener('click', () => {
            const targetId = btn.getAttribute('data-target');
            const input = document.getElementById(targetId);
            const icon = btn.querySelector('i');
            
            if (input.type === 'password') {
                input.type = 'text';
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                input.type = 'password';
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
    });
}

/**
 * Show field-specific error
 */
function showFieldError(fieldId, message) {
    const field = document.getElementById(fieldId);
    if (!field) return;
    
    field.classList.add('error');
    
    // Create error message element
    const errorEl = document.createElement('span');
    errorEl.className = 'error-message';
    errorEl.textContent = message;
    
    // Insert after the input or its wrapper
    const parent = field.closest('.form-group') || field.parentElement;
    const existingError = parent.querySelector('.error-message');
    if (!existingError) {
        parent.appendChild(errorEl);
    }
}

/**
 * Clear all form errors
 */
function clearErrors() {
    document.querySelectorAll('.error').forEach(el => el.classList.remove('error'));
    document.querySelectorAll('.error-message').forEach(el => el.remove());
    document.querySelectorAll('.alert').forEach(el => el.remove());
}

/**
 * Show form alert
 */
function showFormAlert(type, message) {
    // Remove existing alerts
    document.querySelectorAll('.alert').forEach(el => el.remove());
    
    const alertEl = document.createElement('div');
    alertEl.className = `alert alert-${type}`;
    alertEl.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
        <span>${message}</span>
    `;
    
    const form = document.querySelector('form');
    if (form) {
        form.appendChild(alertEl);
    }
}

/**
 * Set button loading state
 */
function setButtonLoading(btn, isLoading) {
    if (isLoading) {
        btn.disabled = true;
        btn.dataset.originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Please wait...';
    } else {
        btn.disabled = false;
        btn.innerHTML = btn.dataset.originalText || 'Submit';
    }
}

/**
 * Redirect to dashboard
 */
function redirectToDashboard() {
    window.location.href = '/dashboard.html';
}

/**
 * Redirect to login
 */
function redirectToLogin() {
    window.location.href = '/login.html';
}
