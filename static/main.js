// AI Resume Analyzer - Main JavaScript File

// Global app configuration
const ResumeAnalyzer = {
    config: {
        maxFileSize: 16 * 1024 * 1024, // 16MB
        allowedTypes: ['application/pdf'],
        apiEndpoints: {
            analysis: '/api/analysis/',
            analyses: '/api/analyses',
            userStats: '/api/user/stats'
        }
    },
    
    // Initialize the application
    init() {
        this.bindEvents();
        this.initTheme();
        this.initAnimations();
        this.checkBrowserSupport();
    },
    
    // Initialize theme
    initTheme() {
        const savedTheme = localStorage.getItem('theme') || 'dark';
        document.documentElement.setAttribute('data-theme', savedTheme);
        this.updateThemeIcon(savedTheme);
        
        // Theme toggle button
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => {
                const currentTheme = document.documentElement.getAttribute('data-theme');
                const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
                document.documentElement.setAttribute('data-theme', newTheme);
                localStorage.setItem('theme', newTheme);
                this.updateThemeIcon(newTheme);
                
                // Add transition effect
                document.body.style.transition = 'background 0.5s ease';
            });
        }
    },
    
    updateThemeIcon(theme) {
        const icon = document.querySelector('#themeToggle i');
        if (icon) {
            icon.className = theme === 'dark' ? 'fas fa-sun text-xl' : 'fas fa-moon text-xl';
        }
    },
    
    // Initialize animations
    initAnimations() {
        // Fade in elements on scroll
        const observerOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -100px 0px'
        };
        
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-fadeIn');
                    observer.unobserve(entry.target);
                }
            });
        }, observerOptions);
        
        document.querySelectorAll('.glass-card, .stat-card').forEach(el => {
            observer.observe(el);
        });
        
        // Add hover glow effect to cards
        document.querySelectorAll('.glass-card').forEach(card => {
            card.addEventListener('mouseenter', function() {
                this.style.boxShadow = '0 20px 60px rgba(168, 85, 247, 0.4)';
            });
            card.addEventListener('mouseleave', function() {
                this.style.boxShadow = '0 20px 60px rgba(0, 0, 0, 0.3)';
            });
        });
    },
    
    // Bind event listeners
    bindEvents() {
        // File upload handling
        const fileInputs = document.querySelectorAll('input[type="file"]');
        fileInputs.forEach(input => {
            input.addEventListener('change', this.handleFileSelect.bind(this));
        });
        
        // Form submissions
        const forms = document.querySelectorAll('form');
        forms.forEach(form => {
            form.addEventListener('submit', this.handleFormSubmit.bind(this));
        });
        
        // Navigation active states
        this.setActiveNavigation();
        
        // Auto-hide alerts
        this.autoHideAlerts();
    },
    
    // Handle file selection with validation
    handleFileSelect(event) {
        const file = event.target.files[0];
        if (!file) return;
        
        // Validate file type
        if (!this.config.allowedTypes.includes(file.type)) {
            this.showAlert('Only PDF files are allowed.', 'error');
            event.target.value = '';
            return;
        }
        
        // Validate file size
        if (file.size > this.config.maxFileSize) {
            this.showAlert('File size must be less than 16MB.', 'error');
            event.target.value = '';
            return;
        }
        
        // Show file info
        this.displayFileInfo(file, event.target);
    },
    
    // Display selected file information
    displayFileInfo(file, input) {
        const fileSize = (file.size / 1024 / 1024).toFixed(2);
        const fileName = file.name;
        
        // Create or update file info display
        let fileInfo = input.parentElement.querySelector('.file-info');
        if (!fileInfo) {
            fileInfo = document.createElement('div');
            fileInfo.className = 'file-info mt-2';
            input.parentElement.appendChild(fileInfo);
        }
        
        fileInfo.innerHTML = `
            <div class="alert alert-success mb-0">
                <i class="fas fa-file-pdf me-2"></i>
                <strong>${fileName}</strong> (${fileSize} MB)
                <button type="button" class="btn-close float-end" onclick="ResumeAnalyzer.clearFile('${input.id}')"></button>
            </div>
        `;
        fileInfo.style.display = 'block';
    },
    
    // Clear selected file
    clearFile(inputId) {
        const input = document.getElementById(inputId);
        if (input) {
            input.value = '';
            const fileInfo = input.parentElement.querySelector('.file-info');
            if (fileInfo) {
                fileInfo.style.display = 'none';
            }
        }
    },
    
    // Handle form submissions
    handleFormSubmit(event) {
        const form = event.target;
        
        // Add loading state to submit button
        const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
        if (submitBtn) {
            const originalText = submitBtn.innerHTML;
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
            
            // Restore button state if form validation fails
            setTimeout(() => {
                if (form.querySelector('.is-invalid')) {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalText;
                }
            }, 100);
        }
    },
    
    // Show alert messages
    showAlert(message, type = 'info') {
        const alertContainer = document.querySelector('.container');
        if (!alertContainer) return;
        
        const alertClass = {
            'success': 'alert-success',
            'error': 'alert-danger',
            'warning': 'alert-warning',
            'info': 'alert-info'
        }[type] || 'alert-info';
        
        const alertIcon = {
            'success': 'fa-check-circle',
            'error': 'fa-exclamation-triangle',
            'warning': 'fa-exclamation-circle',
            'info': 'fa-info-circle'
        }[type] || 'fa-info-circle';
        
        const alertHtml = `
            <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
                <i class="fas ${alertIcon} me-2"></i>
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        const existingAlert = alertContainer.querySelector('.alert');
        if (existingAlert) {
            existingAlert.outerHTML = alertHtml;
        } else {
            alertContainer.insertAdjacentHTML('afterbegin', alertHtml);
        }
    },
    
    // Auto-hide alerts after 5 seconds
    autoHideAlerts() {
        const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(alert => {
            setTimeout(() => {
                if (alert.parentNode) {
                    const bsAlert = new bootstrap.Alert(alert);
                    bsAlert.close();
                }
            }, 5000);
        });
    },
    
    // Set active navigation item
    setActiveNavigation() {
        const currentPath = window.location.pathname;
        const navLinks = document.querySelectorAll('.navbar-nav .nav-link');
        
        navLinks.forEach(link => {
            const href = link.getAttribute('href');
            if (href && currentPath === href) {
                link.classList.add('active');
            } else if (href === '/' && currentPath === '/') {
                link.classList.add('active');
            }
        });
    },
    
    // Initialize tooltips
    initTooltips() {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.forEach(function (tooltipTriggerEl) {
            new bootstrap.Tooltip(tooltipTriggerEl);
        });
    },
    
    // Initialize progress bars with animation
    initProgressBars() {
        const progressBars = document.querySelectorAll('.progress-bar');
        progressBars.forEach(bar => {
            const width = bar.style.width;
            bar.style.width = '0%';
            setTimeout(() => {
                bar.style.width = width;
            }, 500);
        });
    },
    
    // Check browser support
    checkBrowserSupport() {
        // Check for essential features
        if (!window.fetch || !window.FormData || !window.FileReader) {
            this.showAlert('Your browser may not support all features. Please update to a modern browser.', 'warning');
        }
    },
    
    // Utility function to format file sizes
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    },
    
    // Utility function to format dates
    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    },
    
    // Copy text to clipboard
    copyToClipboard(text) {
        if (navigator.clipboard && window.isSecureContext) {
            navigator.clipboard.writeText(text).then(() => {
                this.showAlert('Copied to clipboard!', 'success');
            });
        } else {
            // Fallback for older browsers
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            try {
                document.execCommand('copy');
                this.showAlert('Copied to clipboard!', 'success');
            } catch (err) {
                this.showAlert('Could not copy to clipboard.', 'error');
            }
            document.body.removeChild(textArea);
        }
    },
    
    // Smooth scroll to element
    scrollTo(elementId) {
        const element = document.getElementById(elementId);
        if (element) {
            element.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    }
};

// Dashboard specific functions
const Dashboard = {
    // Load analysis details
    loadAnalysisDetails(analysisId) {
        const modal = document.getElementById('analysisModal');
        const modalBody = document.getElementById('analysisModalBody');
        
        if (!modal || !modalBody) return;
        
        // Show loading state
        modalBody.innerHTML = `
            <div class="text-center py-4">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-2 text-muted">Loading analysis details...</p>
            </div>
        `;
        
        // Fetch analysis data
        fetch(`/api/analysis/${analysisId}`)
            .then(response => response.json())
            .then(data => {
                this.renderAnalysisDetails(data, modalBody);
            })
            .catch(error => {
                modalBody.innerHTML = `
                    <div class="text-center py-4">
                        <i class="fas fa-exclamation-triangle fa-3x text-danger mb-3"></i>
                        <h5 class="text-danger">Error Loading Analysis</h5>
                        <p class="text-muted">Unable to load analysis details. Please try again.</p>
                    </div>
                `;
            });
    },
    
    // Render analysis details in modal
    renderAnalysisDetails(data, container) {
        const strengthsList = data.strengths && data.strengths.length > 0 
            ? '<ul class="list-unstyled">' + data.strengths.map(s => `<li class="mb-1"><i class="fas fa-plus text-success me-2"></i>${s}</li>`).join('') + '</ul>'
            : '<p class="text-muted">No strengths identified</p>';
            
        const improvementsList = data.improvements && data.improvements.length > 0
            ? '<ul class="list-unstyled">' + data.improvements.map(i => `<li class="mb-1"><i class="fas fa-arrow-up text-warning me-2"></i>${i}</li>`).join('') + '</ul>'
            : '<p class="text-muted">No improvements suggested</p>';
        
        container.innerHTML = `
            <div class="row">
                <div class="col-12 mb-3">
                    <h6><i class="fas fa-file-pdf text-danger me-2"></i>Resume: ${data.filename}</h6>
                    <small class="text-muted">Analyzed on ${ResumeAnalyzer.formatDate(data.created_at)}</small>
                </div>
            </div>
            
            ${data.match_score ? `
            <div class="row mb-3">
                <div class="col-12">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <span>Match Score:</span>
                        <span class="badge bg-${data.match_score >= 80 ? 'success' : (data.match_score >= 60 ? 'warning' : 'danger')} fs-6">
                            ${data.match_score}%
                        </span>
                    </div>
                    <div class="progress" style="height: 10px;">
                        <div class="progress-bar bg-${data.match_score >= 80 ? 'success' : (data.match_score >= 60 ? 'warning' : 'danger')}" 
                             style="width: ${data.match_score}%"></div>
                    </div>
                </div>
            </div>
            ` : ''}
            
            <div class="row">
                <div class="col-12 mb-3">
                    <h6><i class="fas fa-clipboard-list me-2"></i>Summary</h6>
                    <p class="text-muted">${data.summary || 'No summary available'}</p>
                </div>
            </div>
            
            <div class="row">
                <div class="col-md-6 mb-3">
                    <h6><i class="fas fa-check-circle text-success me-2"></i>Strengths</h6>
                    ${strengthsList}
                </div>
                <div class="col-md-6 mb-3">
                    <h6><i class="fas fa-exclamation-triangle text-warning me-2"></i>Areas for Improvement</h6>
                    ${improvementsList}
                </div>
            </div>
            
            ${data.analysis_duration ? `
            <div class="row">
                <div class="col-12">
                    <small class="text-muted">
                        <i class="fas fa-clock me-1"></i>Analysis completed in ${data.analysis_duration.toFixed(2)} seconds
                    </small>
                </div>
            </div>
            ` : ''}
        `;
    }
};

// Form validation utilities
const FormValidator = {
    // Validate email format
    isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    },
    
    // Validate password strength
    validatePasswordStrength(password) {
        const checks = {
            length: password.length >= 6,
            uppercase: /[A-Z]/.test(password),
            lowercase: /[a-z]/.test(password),
            number: /\d/.test(password),
            special: /[!@#$%^&*]/.test(password)
        };
        
        const score = Object.values(checks).filter(Boolean).length;
        return { checks, score };
    },
    
    // Real-time form validation
    setupRealTimeValidation() {
        const inputs = document.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            input.addEventListener('blur', this.validateField.bind(this));
            input.addEventListener('input', this.clearFieldError.bind(this));
        });
    },
    
    // Validate individual field
    validateField(event) {
        const field = event.target;
        const value = field.value.trim();
        
        // Skip if field is optional and empty
        if (!field.required && !value) return;
        
        let isValid = true;
        let errorMessage = '';
        
        // Email validation
        if (field.type === 'email' && value) {
            isValid = this.isValidEmail(value);
            errorMessage = 'Please enter a valid email address';
        }
        
        // Password validation
        if (field.type === 'password' && value) {
            const strength = this.validatePasswordStrength(value);
            if (strength.score < 2) {
                isValid = false;
                errorMessage = 'Password is too weak';
            }
        }
        
        // Update field appearance
        if (isValid) {
            field.classList.remove('is-invalid');
            field.classList.add('is-valid');
        } else {
            field.classList.remove('is-valid');
            field.classList.add('is-invalid');
            this.showFieldError(field, errorMessage);
        }
    },
    
    // Clear field error state
    clearFieldError(event) {
        const field = event.target;
        field.classList.remove('is-invalid', 'is-valid');
        const feedback = field.parentElement.querySelector('.invalid-feedback');
        if (feedback) {
            feedback.style.display = 'none';
        }
    },
    
    // Show field error message
    showFieldError(field, message) {
        let feedback = field.parentElement.querySelector('.invalid-feedback');
        if (!feedback) {
            feedback = document.createElement('div');
            feedback.className = 'invalid-feedback';
            field.parentElement.appendChild(feedback);
        }
        feedback.textContent = message;
        feedback.style.display = 'block';
    }
};

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    ResumeAnalyzer.init();
    FormValidator.setupRealTimeValidation();
    
    // Make functions globally available
    window.ResumeAnalyzer = ResumeAnalyzer;
    window.Dashboard = Dashboard;
    window.FormValidator = FormValidator;
    
    // Legacy function support
    window.viewAnalysis = function(analysisId) {
        Dashboard.loadAnalysisDetails(analysisId);
        const modal = new bootstrap.Modal(document.getElementById('analysisModal'));
        modal.show();
    };
    
    window.analyzeAnother = function() {
        window.location.href = '/';
    };
});

// Service worker registration (for PWA support)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        navigator.serviceWorker.register('/static/sw.js')
            .then(registration => {
                console.log('SW registered: ', registration);
            })
            .catch(registrationError => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}
