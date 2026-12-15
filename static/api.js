/**
 * Unified API Client for Cart, Wishlist, and Product operations
 * Minimal JavaScript using DRF backend
 */

// ─────────────── API Configuration ───────────────────────────────────────
const API = {
    BASE_URL: '/api/v1',
    CART: '/api/v1/cart',
    WISHLIST: '/api/v1/wishlist',
    
    getCSRFToken() {
        const token = document.querySelector('meta[name="csrf-token"]');
        if (token) return token.getAttribute('content');
        
        const field = document.querySelector('[name=csrfmiddlewaretoken]');
        if (field) return field.value;
        
        return this._getCookie('csrftoken');
    },
    
    _getCookie(name) {
        if (!document.cookie) return null;
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            const [key, value] = cookie.trim().split('=');
            if (key === name) return decodeURIComponent(value);
        }
        return null;
    },
    
    async request(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            }
        };
        
        try {
            const response = await fetch(url, { ...defaultOptions, ...options });
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.detail || data.message || 'Request failed');
            }
            
            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }
};

// ─────────────── CART API ────────────────────────────────────────────────
const CartAPI = {
    async getCart() {
        return API.request(`${API.CART}/`);
    },
    
    async addItem(productId, quantity = 1) {
        return API.request(`${API.CART}/add_item/`, {
            method: 'POST',
            body: JSON.stringify({ product_id: productId, quantity })
        });
    },
    
    async updateItem(productId, quantity) {
        return API.request(`${API.CART}/update_item/`, {
            method: 'POST',
            body: JSON.stringify({ product_id: productId, quantity })
        });
    },
    
    async removeItem(productId) {
        return API.request(`${API.CART}/remove_item/`, {
            method: 'POST',
            body: JSON.stringify({ product_id: productId })
        });
    },
    
    async clear() {
        return API.request(`${API.CART}/clear/`, { method: 'POST' });
    },
    
    async getCount() {
        return API.request(`${API.CART}/count/`);
    }
};

// ─────────────── WISHLIST API ───────────────────────────────────────────
const WishlistAPI = {
    async getWishlist() {
        return API.request(`${API.WISHLIST}/`);
    },
    
    async toggle(productId) {
        return API.request(`${API.WISHLIST}/toggle/`, {
            method: 'POST',
            body: JSON.stringify({ product_id: productId })
        });
    },
    
    async getCount() {
        return API.request(`${API.WISHLIST}/count/`);
    },
    
    async checkProduct(productId) {
        return API.request(`${API.WISHLIST}/check_product/?product_id=${productId}`);
    }
};

// ─────────────── UI HELPERS ─────────────────────────────────────────────
function showNotification(message, type = 'success') {
    const icon = {
        'success': '✓',
        'error': '✗',
        'info': 'ℹ'
    }[type] || 'ℹ';
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show`;
    alert.style.cssText = 'position: fixed; top: 60px; right: 20px; z-index: 9999; min-width: 300px; border-radius: 8px; padding: 16px; animation: slideIn 0.3s ease;';
    alert.innerHTML = `
        <strong>${icon} ${type === 'success' ? 'Success!' : type === 'error' ? 'Error!' : 'Info'}</strong><br>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(alert);
    setTimeout(() => alert.remove(), 3000);
}

function updateBadge(badgeId, count) {
    const badge = document.getElementById(badgeId);
    if (badge) {
        badge.textContent = count;
        badge.style.display = count > 0 ? 'inline-block' : 'none';
    }
}

// ─────────────── GLOBAL FUNCTIONS ───────────────────────────────────────
async function addToCart(productId, quantity = 1) {
    try {
        const data = await CartAPI.addItem(productId, quantity);
        updateBadge('cartBadge', data.cart_count);
        showNotification(data.message, 'success');
        return data;
    } catch (error) {
        showNotification(error.message, 'error');
    }
}

async function updateCartItem(productId, quantity) {
    try {
        const data = await CartAPI.updateItem(productId, quantity);
        updateBadge('cartBadge', data.cart_count);
        showNotification(data.message, 'success');
        return data;
    } catch (error) {
        showNotification(error.message, 'error');
    }
}

async function removeCartItem(productId) {
    try {
        const data = await CartAPI.removeItem(productId);
        updateBadge('cartBadge', data.cart_count);
        showNotification(data.message, 'success');
        return data;
    } catch (error) {
        showNotification(error.message, 'error');
    }
}

async function clearCart() {
    if (!confirm('Are you sure you want to clear your entire cart?')) return;
    
    try {
        const data = await CartAPI.clear();
        updateBadge('cartBadge', 0);
        showNotification(data.message, 'success');
        setTimeout(() => location.reload(), 1500);
    } catch (error) {
        showNotification(error.message, 'error');
    }
}

async function toggleWishlist(productId) {
    try {
        const data = await WishlistAPI.toggle(productId);
        updateBadge('wishBadge', data.wishlist_count);
        
        // Update heart icon
        document.querySelectorAll(`[data-wish="${productId}"]`).forEach(heart => {
            heart.textContent = data.is_in_wishlist ? '♥' : '♡';
            heart.style.color = data.is_in_wishlist ? '#dc3545' : '#999';
        });
        
        showNotification(data.message, 'success');
        return data;
    } catch (error) {
        showNotification(error.message, 'error');
    }
}

// ─────────────── INITIALIZATION ─────────────────────────────────────────
async function initializeBadges() {
    try {
        const cartData = await CartAPI.getCount();
        updateBadge('cartBadge', cartData.cart_count);
    } catch (error) {
        console.error('Error initializing cart badge:', error);
    }
    
    try {
        const wishlistData = await WishlistAPI.getCount();
        updateBadge('wishBadge', wishlistData.wishlist_count);
    } catch (error) {
        console.error('Error initializing wishlist badge:', error);
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', initializeBadges);

// Update badges when page becomes visible
document.addEventListener('visibilitychange', () => {
    if (!document.hidden) initializeBadges();
});
