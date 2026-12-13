// ─────────────── Add to Cart Function ───────────────────────────────────
// Uses Django backend with AJAX for cart operations

const csrftoken = () => {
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

function showNotice(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 3000);
}

function addToCart(productId, qty = 1, size = '') {
    // Send add to cart request
    const payload = {
        product_id: productId,
        quantity: qty
    };

    fetch('/api/v1/cart/add_item/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken()
        },
        body: JSON.stringify(payload),
        credentials: 'include'  // Include cookies for session authentication
    })
    .then(response => {
        if (response.status === 401) {
            // Unauthenticated - redirect to login
            showNotice('Please login to add items to cart', 'warning');
            window.location.href = '/login/?next=/product/';
            return;
        }
        return response.json();
    })
    .then(data => {
        if (data && data.success) {
            showNotice(data.message, 'success');
            updateCartBadge(data.cart_count);
        } else if (data) {
            showNotice(data.message || 'Failed to add item to cart', 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotice('Error adding item to cart', 'danger');
    });
}

function updateCartBadge(count) {
    const badge = document.getElementById('cartBadge');
    if (badge) {
        badge.textContent = count;
    }
}

// Old localStorage-based functions (commented out but kept for reference)
// const CART_KEY='girlsauraa_cart';
// const cartItems=()=>JSON.parse(localStorage.getItem(CART_KEY)||'[]');
// const saveCart=items=>{localStorage.setItem(CART_KEY,JSON.stringify(items));updateBadges()};
// const storeProducts=JSON.parse(document.querySelector('#product-catalog')?.textContent||'[]');
// function getStoreProduct(id){return storeProducts.find(product=>Number(product.id)===Number(id))||(typeof getProduct==='function'?getProduct(id):null)}
// function cartMoney(amount){return typeof money==='function'?money(amount):'₹'+Number(amount).toLocaleString('en-IN')}
// function addToCart(id,qty=1,size=''){let items=cartItems(),existing=items.find(i=>i.id===id&&i.size===size);existing?existing.qty+=qty:items.push({id,qty,size});saveCart(items);showNotice('Added to your bag ✨')}
// function updateQty(id,size,delta){let items=cartItems(),item=items.find(i=>i.id===id&&i.size===size);if(!item)return;item.qty+=delta;if(item.qty<1)items=items.filter(i=>i!==item);saveCart(items);renderCart()}
// function removeCart(id,size){saveCart(cartItems().filter(i=>!(i.id===id&&i.size===size)));renderCart();showNotice('Removed from your bag')}
// function cartTotal(){return cartItems().reduce((sum,i)=>sum+(getStoreProduct(i.id)?.price||0)*i.qty,0)}
