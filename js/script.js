const route = name => window.GirlsAuraaUrls?.[name] || name + '.html';
const money = n => '₹' + Number(n).toLocaleString('en-IN');
document.addEventListener('DOMContentLoaded', () => { const page = document.body.dataset.page; if (page === 'home') renderHome(); if (page === 'shop') renderShop(); if (page === 'product') renderProductV2(); if (page === 'cart') renderCart(); if (page === 'wishlist') renderWishlistAPI(); if (page === 'checkout') renderCheckout(); if (page === 'orders') renderOrders(); if (page === 'profile') renderProfile(); if (page === 'payment') renderPayment() });
function renderProductV2() { const p = getProduct(new URLSearchParams(location.search).get('id')) || PRODUCTS[0]; let qty = 1; const colours = p.category === 'Clothing' ? ['Rose Pink', 'Ivory', 'Black'] : ['Natural', 'Berry Pink', 'Peach Glow']; const suggested = PRODUCTS.filter(item => item.category === p.category && item.id !== p.id).slice(0, 4); document.querySelector('#productDetail').innerHTML = `<div class="detail-image" style="background-image:url('${p.image}')"></div><div class="detail-info"><div class="eyebrow">${p.category}</div><h1>${p.name}</h1><div class="rating">★ ${p.rating} <span>(${p.stock + 112} verified ratings)</span></div><div class="detail-price">${money(p.price)} <span class="old-price">${money(p.oldPrice)}</span> <span class="discount">${Math.round((1 - p.price / p.oldPrice) * 100)}% OFF</span></div><p>${p.description}</p><div class="offer-box"><b>Offers for you</b><p>✨ Extra 10% off on 2 or more items</p><p>🚚 Free delivery on orders above ₹999</p><p>↩ Easy 7-day returns</p></div><b>Colour</b><div class="colour-row">${colours.map((colour, index) => `<button class="colour ${index ? '' : 'selected'}">${colour}</button>`).join('')}</div>${p.sizes.length ? `<b>Select size</b><div class="size-row">${p.sizes.map((size, index) => `<button class="size ${index ? '' : 'selected'}">${size}</button>`).join('')}</div>` : '<p><b>Variant:</b> One size</p>'}<b>Quantity</b><div class="quantity-row"><div class="quantity"><button id="minus">−</button><span id="qty">1</span><button id="plus">+</button></div></div><div class="detail-actions"><button class="btn btn-outline" id="addProduct">Add to Cart</button><button class="btn" id="buyNow">Buy Now</button></div><div class="review-card"><div><b>Customer reviews</b><span>★ ${p.rating} / 5</span></div><p>“Lovely quality and exactly as shown in the photos. I would buy it again.”</p><small>— Verified buyer</small></div></div><section class="suggested-products"><div class="section-head"><div><div class="eyebrow">You may also like</div><h2>Suggested products</h2></div><a class="text-link" href="${route('shop')}?category=${p.category}">See more →</a></div><div class="product-grid">${suggested.map(productCard).join('')}</div></section>`; const selectedSize = () => document.querySelector('.size.selected')?.textContent || ''; document.querySelectorAll('.size,.colour').forEach(button => button.addEventListener('click', () => { button.parentElement.querySelectorAll('button').forEach(item => item.classList.remove('selected')); button.classList.add('selected') })); document.querySelector('#plus').onclick = () => document.querySelector('#qty').textContent = ++qty; document.querySelector('#minus').onclick = () => { if (qty > 1) document.querySelector('#qty').textContent = --qty }; document.querySelector('#addProduct').onclick = () => addToCart(p.id, qty, selectedSize()); document.querySelector('#buyNow').onclick = () => { addToCart(p.id, qty, selectedSize()); location.href = route('checkout') } }
function renderHome() { document.querySelector('#featured').innerHTML = PRODUCTS.slice(0, 4).map(productCard).join(''); document.querySelector('#newArrivals').innerHTML = PRODUCTS.slice(4).map(productCard).join('') }
function renderShop() {
    console.log('[renderShop] Starting...');
    
    const grid = document.querySelector('#shopGrid');
    const search = document.querySelector('#shopSearch');
    const sort = document.querySelector('#sort');
    const categoryCheckboxes = document.querySelectorAll('.category-checkbox');
    const priceRange = document.querySelector('#priceRange');
    const resultsText = document.querySelector('#results');
    
    console.log('[renderShop] Elements found:', {
        grid: !!grid,
        search: !!search,
        sort: !!sort,
        checkboxes: categoryCheckboxes.length,
        priceRange: !!priceRange,
        results: !!resultsText
    });
    
    if (!grid || categoryCheckboxes.length === 0) {
        console.error('[renderShop] Required elements not found!');
        return;
    }
    
    let params = new URLSearchParams(location.search);
    search.value = params.get('q') || '';
    
    // Update price range from URL if present
    if (params.get('max_price')) {
        priceRange.value = params.get('max_price');
        document.querySelector('#priceValue').textContent = money(priceRange.value);
    }
    
    // Function to fetch and render products
    async function fetchAndRenderProducts() {
        try {
            console.log('[fetchAndRenderProducts] Called');
            
            // Build query parameters
            const queryParams = new URLSearchParams();
            
            // Get selected categories
            const selectedCategories = Array.from(categoryCheckboxes)
                .filter(cb => cb.checked)
                .map(cb => cb.value);
            
            console.log('[fetchAndRenderProducts] Selected categories:', selectedCategories);
            
            if (selectedCategories.length > 0) {
                queryParams.append('category', selectedCategories.join(','));
            }
            
            // Add search term
            if (search.value.trim()) {
                queryParams.append('search', search.value.trim());
            }
            
            // Add price filter
            if (priceRange.value !== '2500') {
                queryParams.append('max_price', priceRange.value);
            }
            
            // Add sort
            if (sort.value !== 'popular') {
                queryParams.append('sort', sort.value);
            }
            
            const url = `/api/products/?${queryParams.toString()}`;
            console.log('[fetchAndRenderProducts] Fetching:', url);
            
            // Show loading state
            grid.innerHTML = '<p style="grid-column: 1/-1; text-align: center; padding: 40px; color: #999;">Loading products...</p>';
            
            // Fetch products from API
            const response = await fetch(url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            console.log('[fetchAndRenderProducts] Response status:', response.status);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            const products = data.results || [];
            
            console.log('[fetchAndRenderProducts] Products received:', products.length);
            
            // Render products
            if (products.length === 0) {
                grid.innerHTML = '<p style="grid-column: 1/-1; text-align: center; padding: 40px; color: #999;">No products found matching your filters.</p>';
                resultsText.textContent = '0 products found';
            } else {
                grid.innerHTML = products.map(product => createProductCard(product)).join('');
                resultsText.textContent = `${products.length} lovely finds`;
            }
        } catch (error) {
            console.error('[fetchAndRenderProducts] Error:', error);
            grid.innerHTML = '<p style="grid-column: 1/-1; text-align: center; padding: 40px; color: red;">Error loading products.<br><small>' + error.message + '</small></p>';
        }
    }
    
    // Create product card HTML
    function createProductCard(product) {
        const price = parseFloat(product.price);
        const discountPrice = product.discount_price ? parseFloat(product.discount_price) : null;
        const hasDiscount = discountPrice && discountPrice < price;
        const discountPercent = hasDiscount ? Math.round((1 - discountPrice / price) * 100) : 0;
        const displayPrice = hasDiscount ? discountPrice : price;
        const image = product.product_img ? (product.product_img.startsWith('/') ? product.product_img : '/media/' + product.product_img) : '/static/placeholder.jpg';
        
        return `
            <article class="product-card">
                ${hasDiscount ? `<span class="product-offer">${discountPercent}% OFF</span>` : ''}
                <button class="heart" data-wish="${product.id}" onclick="toggleWishlist(${product.id}); return false;">
                    ♡
                </button>
                <a href="/product/?id=${product.id}" class="product-img">
                    <img src="${image}" alt="${product.product_name}" style="width: 100%; height: 100%; object-fit: cover;">
                </a>
                <div class="product-info">
                    <div class="rating">
                        ★ 4.8 <span>(124 ratings)</span>
                    </div>
                    <h3>${product.product_name}</h3>
                    <div class="price">
                        ₹${displayPrice.toFixed(2)}
                        ${hasDiscount ? `<span class="old-price">₹${price.toFixed(2)}</span>` : ''}
                    </div>
                    <p class="delivery-note">Free delivery</p>
                    <button type="button" class="card-add" onclick="addToCart(${product.id}, 1)">
                        Add to Cart
                    </button>
                </div>
            </article>
        `;
    }
    
    // Event listeners for filters
    console.log('[renderShop] Adding event listeners to', categoryCheckboxes.length, 'checkboxes');
    categoryCheckboxes.forEach((checkbox, index) => {
        console.log('[renderShop] Checkbox', index, ':', checkbox.value, '- checked:', checkbox.checked);
        checkbox.addEventListener('change', (e) => {
            console.log('[checkbox] Change event on checkbox', index, '(', e.target.value, ') - checked:', e.target.checked);
            fetchAndRenderProducts();
        });
    });
    
    search.addEventListener('input', () => {
        console.log('[search] Input event:', search.value);
        fetchAndRenderProducts();
    });
    
    sort.addEventListener('change', () => {
        console.log('[sort] Change event:', sort.value);
        fetchAndRenderProducts();
    });
    
    priceRange.addEventListener('input', () => {
        console.log('[priceRange] Input event:', priceRange.value);
        document.querySelector('#priceValue').textContent = money(priceRange.value);
        fetchAndRenderProducts();
    });
    
    console.log('[renderShop] Setup complete - waiting for user interaction');
}
function renderProduct() { let p = getProduct(new URLSearchParams(location.search).get('id')) || PRODUCTS[0], selected = p.sizes[0] || ''; document.querySelector('#productDetail').innerHTML = `<div class="detail-image" style="background-image:url('${p.image}')"></div><div class="detail-info"><div class="eyebrow">${p.category}</div><h1>${p.name}</h1><div class="rating">★★★★★ <span>${p.rating} · Loved by our community</span></div><div class="detail-price">${money(p.price)} <span class="old-price">${money(p.oldPrice)}</span></div><p>${p.description}</p><p><b>In stock:</b> ${p.stock} pieces ready to ship</p>${p.sizes.length ? `<b>Select size</b><div class="size-row">${p.sizes.map((s, i) => `<button class="size ${i ? '' : 'selected'}" onclick="this.parentElement.querySelectorAll('.size').forEach(x=>x.classList.remove('selected'));this.classList.add('selected')">${s}</button>`).join('')}</div>` : ''}<b>Quantity</b><div class="quantity-row"><div class="quantity"><button id="minus">−</button><span id="qty">1</span><button id="plus">+</button></div></div><div class="detail-actions"><button class="btn" id="addProduct">Add to Cart</button><button class="btn btn-outline" onclick="toggleWish(${p.id})">♡ Wishlist</button></div><div class="panel"><b>Reviews</b><p>“Beautiful quality and exactly as pictured!” — Priya</p></div></div>`; let qty = 1; document.querySelector('#plus').onclick = () => document.querySelector('#qty').textContent = ++qty; document.querySelector('#minus').onclick = () => { if (qty > 1) document.querySelector('#qty').textContent = --qty }; document.querySelector('#addProduct').onclick = () => addToCart(p.id, qty, document.querySelector('.size.selected')?.textContent || '') }
// function renderCart() { let root = document.querySelector('#cartContent'), items = cartItems(); if (!items.length) { root.innerHTML = '<div class="empty"><h2>Your bag is waiting for something lovely.</h2><a class="btn" href="' + route('shop') + '">Continue Shopping</a></div>'; return } root.innerHTML = `<div class="cart-layout"><div>${items.map(i => { let p = getStoreProduct(i.id); if (!p) return ''; return `<div class="cart-item"><div class="cart-thumb" style="background-image:url('${p.image}')"></div><div><b>${p.name}</b><p>${i.size ? 'Size: ' + i.size : ''}</p><div class="quantity"><button onclick="updateQty(${i.id},'${i.size}',-1)">−</button><span>${i.qty}</span><button onclick="updateQty(${i.id},'${i.size}',1)">+</button></div></div><div class="price-block"><b>${cartMoney(p.price * i.qty)}</b><br><button class="remove" onclick="removeCart(${i.id},'${i.size}')">Remove</button></div></div>` }).join('')}</div>${summaryHTML()}</div>` }
// function summaryHTML() { return `<aside class="summary-card"><h3>Order Summary</h3><div class="summary-row"><span>Subtotal</span><span>${cartMoney(cartTotal())}</span></div><div class="summary-row"><span>Delivery</span><span>Free</span></div><div class="summary-row total"><span>Total</span><span>${cartMoney(cartTotal())}</span></div><a class="btn full-btn" href="${route('checkout')}">Proceed to Checkout</a><a class="text-link" href="'+route('shop')+'" style="display:block;text-align:center;margin-top:14px">Continue shopping</a></aside>` }
function renderWishlist() { let root = document.querySelector('#wishlistContent'), items = wishItems(); root.innerHTML = items.length ? `<div class="product-grid">${items.map(id => { let p = getStoreProduct(id); if (!p) return ''; let discount = p.oldPrice > p.price ? `<span class="product-offer">${Math.round((1 - p.price / p.oldPrice) * 100)}% OFF</span>` : ''; let oldPrice = p.oldPrice > p.price ? `<span class="old-price">${cartMoney(p.oldPrice)}</span>` : ''; return `<article class="product-card">${discount}<button class="heart saved" aria-label="Remove from wishlist" onclick="removeWish(${p.id})">♡</button><a href="${route('product')}?id=${p.id}" class="product-img" style="background-image:url('${p.image}')"></a><div class="product-info"><h3>${p.name}</h3><div class="price">${cartMoney(p.price)} ${oldPrice}</div><p class="delivery-note">Free delivery</p><button class="card-add" onclick="addToCart(${p.id})">Add to Cart</button></div></article>` }).join('')}</div>` : '<div class="empty"><h2>Your wishlist is feeling a little empty.</h2><a class="btn" href="' + route('shop') + '">Discover products</a></div>' }
async function renderWishlistAPI() {
    let root = document.querySelector('#wishlistContent');
    if (!root) {
        console.error('Element #wishlistContent not found');
        return;
    }
    try {
        console.log('[Wishlist] Fetching from /api/v1/wishlist/');
        const response = await fetch('/api/v1/wishlist/', {
            method: 'GET',
            headers: {
                'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || ''
            },
            credentials: 'include'
        });
        console.log('[Wishlist] Response status:', response.status);

        if (response.status === 401 || response.status === 403) {
            root.innerHTML = '<div class="empty"><h2>Please login to view your wishlist.</h2><a class="btn" href="/login/?next=/wishlist/">Login</a></div>';
            return;
        }

        const wishlistData = await response.json();
        console.log('[Wishlist] Response data:', wishlistData);

        const items = wishlistData.items || [];
        console.log('[Wishlist] Items count:', items.length);

        if (!items.length) {
            root.innerHTML = '<div class="empty"><h2>Your wishlist is feeling a little empty.</h2><a class="btn" href="/shop/">Discover products</a></div>';
            return;
        }

        const html = `<div class="product-grid">${items.map(item => {
            const p = item.product_detail;
            if (!p) {
                console.warn('[Wishlist] Product detail missing for item:', item);
                return '';
            }

            // Parse prices as numbers
            const price = parseFloat(p.price);
            const discountPrice = parseFloat(p.discount_price);
            const hasDiscount = discountPrice && discountPrice < price;

            const discount = hasDiscount ? `<span class="product-offer">${Math.round((1 - discountPrice / price) * 100)}% OFF</span>` : '';
            const oldPrice = hasDiscount ? `<span class="old-price">₹${price.toFixed(2)}</span>` : '';
            const displayPrice = hasDiscount ? discountPrice : price;

            const image = p.product_img ? (p.product_img.startsWith('http') || p.product_img.startsWith('/media/') ? p.product_img : '/media/' + p.product_img) : '/static/placeholder.jpg';

            console.log('[Wishlist] Rendering product:', p.product_name, 'Price:', price, 'Discount:', discountPrice, 'Image:', image);

            return `<article class="product-card">${discount}<button class="heart saved" aria-label="Remove from wishlist" onclick="removeWishAPI(${p.id})">♥</button><a href="/product-detail/?id=${p.id}" class="product-img" style="background-image:url('${image}')"></a><div class="product-info"><h3>${p.product_name}</h3><div class="price">₹${displayPrice.toFixed(2)} ${oldPrice}</div><p class="delivery-note">Free delivery</p><button class="card-add" onclick="addToCart(${p.id})">Add to Cart</button></div></article>`;
        }).join('')}</div>`;

        console.log('[Wishlist] HTML generated, length:', html.length);
        root.innerHTML = html;
        console.log('[Wishlist] Rendered successfully');
    } catch (error) {
        console.error('[Wishlist] Error:', error);
        root.innerHTML = '<div class="empty"><h2>Error loading wishlist.</h2><p>' + error.message + '</p><a class="btn" href="/shop/">Back to shop</a></div>';
    }
}
function renderCheckout() { document.querySelector('#checkoutContent').innerHTML = `<div class="checkout-layout"><section class="panel"><h2>Delivery address</h2><form onsubmit="event.preventDefault();location.href=route('payment')" class="address-grid"><input required placeholder="Full name" type="text"><input required placeholder="Mobile number" type="text"><input class="wide" required placeholder="House / street address" type="text"><input required placeholder="City" type="text"><input required placeholder="Pincode" type="text"><input class="wide" required placeholder="State" type="text"><button class="btn wide">Continue to payment</button></form></section>${summaryHTML()}</div>` }
function renderPayment() { document.querySelector('#paymentContent').innerHTML = `<div class="checkout-layout"><section class="panel"><div class="eyebrow">Secure payment selection</div><h2>Choose payment method</h2><p style="color:var(--muted)">No payment is processed in this frontend demo.</p><div class="payment-options"><label class="payment-option"><input type="radio" name="pay" checked> <span><b>Cash on Delivery</b><br><small>Pay when your order arrives</small></span></label><label class="payment-option"><input type="radio" name="pay"> <span><b>PhonePe</b><br><small>Future secure UPI handoff</small></span></label><label class="payment-option"><input type="radio" name="pay"> <span><b>Google Pay</b><br><small>Future secure UPI handoff</small></span></label><label class="payment-option"><input type="radio" name="pay"> <span><b>UPI QR Code</b><br><small>Generated by the payment provider later</small></span></label><label class="payment-option"><input type="radio" name="pay"> <span><b>Bank card</b><br><small>Available after secure gateway integration</small></span></label></div><div class="qr-box"><b>Demo QR placeholder</b><div class="qr"></div><small>A backend-generated QR and secure provider flow will appear here later.</small></div><button class="btn full-btn" onclick="showNotice('Payment confirmation requires a future backend integration.')">Continue</button></section>${summaryHTML()}</div>` }
function renderOrders() { document.querySelector('#ordersContent').innerHTML = `<div class="orders">${[['GA-10482', '12 Sep 2026', 'Rose Satin Co-ord Set', '₹1,799', 'Delivered'], ['GA-10367', '28 Aug 2026', 'Dewy Glow Face Serum', '₹699', 'Processing']].map(o => `<article class="order-card"><div class="order-top"><div><b>Order ${o[0]}</b><p>${o[1]} · ${o[2]}</p></div><span class="status ${o[4] === 'Processing' ? 'pending' : ''}">${o[4]}</span></div><b>${o[3]}</b><p><a class="text-link" href="${route('product')}">View order details</a></p></article>`).join('')}</div>` }
function renderProfile() { document.querySelector('#profileContent').innerHTML = `<div class="profile-layout"><section class="panel"><h2>My profile</h2><form onsubmit="event.preventDefault();showNotice('Profile saved locally for demo')"><div class="form-group"><label>Full name</label><input value="Aarohi Sharma" type="text"></div><div class="form-group"><label>Email</label><input value="aarohi@example.com" type="email"></div><div class="form-group"><label>Phone</label><input value="98765 43210" type="text"></div><button class="btn">Save changes</button></form></section><aside class="panel"><h3>Saved address</h3><p>Aarohi Sharma<br>24 Rose Garden Lane<br>Mumbai, Maharashtra 400001</p><a href="orders.html" class="text-link">View order history</a><br><br><a href="login.html" class="btn btn-outline">Logout</a></aside></div>` }
