/**
 * main.js - Main JavaScript File
 * ================================
 * This file handles all the interactive features:
 * 1. Mobile navigation toggle
 * 2. Tab switching (on exchanges page)
 * 3. Star rating interaction
 * 4. Flash message auto-dismiss
 */


// ============================================================
// 1. MOBILE NAVIGATION TOGGLE
// ============================================================
// When the hamburger menu is clicked on mobile, show/hide the nav links

document.addEventListener('DOMContentLoaded', function () {
    const navToggle = document.getElementById('navToggle');
    const navLinks = document.getElementById('navLinks');

    if (navToggle) {
        navToggle.addEventListener('click', function () {
            navLinks.classList.toggle('active');
        });
    }

    // Close nav when clicking outside
    document.addEventListener('click', function (event) {
        if (navLinks && navLinks.classList.contains('active')) {
            if (!event.target.closest('.navbar')) {
                navLinks.classList.remove('active');
            }
        }
    });
});


// ============================================================
// 2. TAB SWITCHING (for My Exchanges page)
// ============================================================
// Switches between "Received" and "Sent" tabs

function switchTab(tabName) {
    // Hide all tab contents
    const tabContents = document.querySelectorAll('.tab-content');
    tabContents.forEach(function (tab) {
        tab.classList.remove('active');
    });

    // Remove active from all tab buttons
    const tabButtons = document.querySelectorAll('.tab-btn');
    tabButtons.forEach(function (btn) {
        btn.classList.remove('active');
    });

    // Show the selected tab content
    const selectedTab = document.getElementById(tabName + '-tab');
    if (selectedTab) {
        selectedTab.classList.add('active');
    }

    // Mark the clicked button as active
    // Find the button that has the matching tabName
    tabButtons.forEach(function (btn) {
        if (btn.textContent.toLowerCase().includes(tabName)) {
            btn.classList.add('active');
        }
    });
}


// ============================================================
// 3. STAR RATING INTERACTION
// ============================================================
// Makes the star rating clickable on the rate exchange page

document.addEventListener('DOMContentLoaded', function () {
    const starRating = document.getElementById('starRating');

    if (starRating) {
        const stars = starRating.querySelectorAll('.star');
        const ratingInput = document.getElementById('ratingValue');

        stars.forEach(function (star) {
            // When a star is clicked
            star.addEventListener('click', function () {
                const value = parseInt(this.getAttribute('data-value'));
                ratingInput.value = value;

                // Update star colors
                stars.forEach(function (s) {
                    const starVal = parseInt(s.getAttribute('data-value'));
                    if (starVal <= value) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });
            });

            // Hover effect
            star.addEventListener('mouseenter', function () {
                const value = parseInt(this.getAttribute('data-value'));
                stars.forEach(function (s) {
                    const starVal = parseInt(s.getAttribute('data-value'));
                    if (starVal <= value) {
                        s.style.color = '#f59e0b';
                    } else {
                        s.style.color = '';
                    }
                });
            });
        });

        // Reset hover when leaving the star container
        starRating.addEventListener('mouseleave', function () {
            const currentRating = parseInt(ratingInput.value);
            stars.forEach(function (s) {
                s.style.color = '';
                const starVal = parseInt(s.getAttribute('data-value'));
                if (starVal <= currentRating) {
                    s.classList.add('active');
                } else {
                    s.classList.remove('active');
                }
            });
        });
    }
});


// ============================================================
// 4. AUTO-DISMISS FLASH MESSAGES
// ============================================================
// Flash messages disappear after 5 seconds

document.addEventListener('DOMContentLoaded', function () {
    const flashMessages = document.querySelectorAll('.flash-message');

    flashMessages.forEach(function (msg) {
        setTimeout(function () {
            msg.style.transition = 'opacity 0.3s, transform 0.3s';
            msg.style.opacity = '0';
            msg.style.transform = 'translateY(-10px)';
            setTimeout(function () {
                msg.remove();
            }, 300);
        }, 5000); // 5 seconds
    });
});


// ============================================================
// 5. SMOOTH SCROLL FOR ANCHOR LINKS
// ============================================================
// Smoothly scrolls to sections when clicking anchor links

document.addEventListener('DOMContentLoaded', function () {
    const anchorLinks = document.querySelectorAll('a[href^="#"]');

    anchorLinks.forEach(function (link) {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            const targetId = this.getAttribute('href');
            const targetElement = document.querySelector(targetId);

            if (targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
});
