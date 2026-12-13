const WISH_KEY='girlsauraa_wishlist';const wishItems=()=>JSON.parse(localStorage.getItem(WISH_KEY)||'[]');
function toggleWish(id){let list=wishItems();list=list.includes(id)?list.filter(x=>x!==id):[...list,id];localStorage.setItem(WISH_KEY,JSON.stringify(list));updateBadges();document.querySelectorAll(`[data-wish="${id}"]`).forEach(x=>x.classList.toggle('saved',list.includes(id)));showNotice(list.includes(id)?'Saved to wishlist ♡':'Removed from wishlist')}
function removeWish(id){localStorage.setItem(WISH_KEY,JSON.stringify(wishItems().filter(x=>x!==id)));updateBadges();renderWishlist()}
