// ─────────────── Wishlist Management (API-based) ──────────────────────────

const csrftoken = () => {
    // First try meta tag
    const token = document.querySelector('meta[name="csrf-token"]');
    if (token) {
        return token.getAttribute('content');
    }
    
    // Then try form field
    const tokenElement = document.querySelector('[name=csrfmiddlewaretoken]');
    if (tokenElement) {
        return tokenElement.value;
    }
    
    // Finally try cookies
    const name = 'csrftoken';
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
};

// Legacy localStorage functions (kept for backward compatibility with product cards)
const WISH_KEY = 'girlsauraa_wishlist';

function getWishItems() {
    return JSON.parse(localStorage.getItem(WISH_KEY) || '[]');
}

function saveWishItems(items) {
    localStorage.setItem(WISH_KEY, JSON.stringify(items));
    updateWishBadge();
    window.dispatchEvent(new CustomEvent('wishlistUpdated', { detail: { count: items.length } }));
}

// API-based wishlist functions
async function toggleWishAPI(productId) {
    if (!productId) return;
    
    try {
        const response = await fetch('/api/v1/wishlist/toggle/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrftoken()
            },
            body: JSON.stringify({ product_id: productId }),
            credentials: 'include'
        });
        
        if (response.status === 401 || response.status === 403) {
            showNotification('Please login to add items to wishlist', 'warning');
            window.location.href = '/login/?next=/wishlist/';
            return;
        }
        
        const data = await response.json();
        
        if (data.success) {
            showNotification(data.message, 'success');
            updateWishBadge();
            updateHeartIcon(productId, data.is_in_wishlist);
        } else {
            showNotification(data.message || 'Failed to update wishlist', 'danger');
        }
    } catch (error) {
        console.error('Error toggling wishlist:', error);
        showNotification('Error updating wishlist', 'danger');
    }
}

async function removeWishAPI(productId) {
    if (!productId) return;
    
    try {
        const response = await fetch('/api/v1/wishlist/toggle/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrftoken()
            },
            body: JSON.stringify({ product_id: productId }),
            credentials: 'include'
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification(data.message, 'success');
            updateWishBadge();
            // Refresh wishlist page if on wishlist page
            if (document.body.dataset.page === 'wishlist') {
                renderWishlistAPI();
            }
        }
    } catch (error) {
        console.error('Error removing from wishlist:', error);
        showNotification('Error updating wishlist', 'danger');
    }
}

async function updateWishBadge() {
    try {
        const response = await fetch('/api/v1/wishlist/count/', {
            method: 'GET',
            headers: {
                'X-CSRFToken': csrftoken()
            },
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            const badge = document.getElementById('wishBadge');
            if (badge) {
                badge.textContent = data.wishlist_count;
                badge.style.display = data.wishlist_count > 0 ? 'inline-block' : 'none';
            }
        }
    } catch (error) {
        console.error('Error fetching wishlist count:', error);
    }
}

function updateHeartIcon(productId, isWished) {
    document.querySelectorAll(`[data-wish="${productId}"]`).forEach(heart => {
        heart.classList.toggle('saved', isWished);
        heart.style.color = isWished ? '#dc3545' : '#999';
        heart.textContent = isWished ? '♥' : '♡';
    });
}

// Legacy function for backward compatibility with product cards
function toggleWish(id) {
    if (!id) return;
    
    // Try API first if user is authenticated
    toggleWishAPI(id);
    
    // Also update localStorage for product card hearts (while API is processing)
    let list = getWishItems();
    const isWished = list.includes(id);
    
    if (isWished) {
        list = list.filter(x => x !== id);
    } else {
        list = [...list, id];
    }
    
    saveWishItems(list);
    updateHeartIcon(id, !isWished);
}

function removeWish(id) {
    removeWishAPI(id);
}

// Initialize badge on page load
document.addEventListener('DOMContentLoaded', function() {
    updateWishBadge();
    
    // Check localStorage for saved items and mark them (for product cards)
    const wishlist = getWishItems();
    document.querySelectorAll('[data-wish]').forEach(heart => {
        const id = parseInt(heart.dataset.wish);
        if (wishlist.includes(id)) {
            heart.classList.add('saved');
            heart.style.color = '#dc3545';
            heart.textContent = '♥';
        } else {
            heart.classList.remove('saved');
            heart.style.color = '#999';
            heart.textContent = '♡';
        }
    });
});

// Listen for wishlist updates from other tabs
window.addEventListener('storage', function(e) {
    if (e.key === WISH_KEY) {
        updateWishBadge();
        const wishlist = getWishItems();
        document.querySelectorAll('[data-wish]').forEach(heart => {
            const id = parseInt(heart.dataset.wish);
            heart.classList.toggle('saved', wishlist.includes(id));
            heart.style.color = wishlist.includes(id) ? '#dc3545' : '#999';
            heart.textContent = wishlist.includes(id) ? '♥' : '♡';
        });
    }
});

// Listen for wishlist updates from current tab
window.addEventListener('wishlistUpdated', function(e) {
    updateWishBadge();
});

// Helper function to show notifications
function showNotification(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.style.cssText = 'position: fixed; top: 60px; right: 20px; z-index: 9999; min-width: 300px; border-radius: 8px; padding: 16px; animation: slideIn 0.3s ease;';
    alertDiv.innerHTML = `
        <strong>${type === 'success' ? '✓ Success!' : type === 'warning' ? '⚠ Warning' : type === 'info' ? 'ℹ Info' : '✗ Error!'}</strong><br>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 3000);
}
