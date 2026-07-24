document.addEventListener("DOMContentLoaded", () => {
  const hero = document.querySelector(".hero");
  const track = document.querySelector(".hero-track");
  const slides = document.querySelectorAll(".hero-slide");
  const dotsContainer = document.querySelector(".hero-dots");

  if (hero && slides.length > 0 && dotsContainer) {
    let index = 0;
    let autoInterval;

    slides.forEach((_, i) => {
      const dot = document.createElement("span");
      if (i === 0) dot.classList.add("active");

      dot.addEventListener("click", () => {
        index = i;
        goToSlide(index);
        resetAuto();
      });

      dotsContainer.appendChild(dot);
    });

    let dots = document.querySelectorAll(".hero-dots span");

    function goToSlide(i) {
      track.scrollTo({
        left: i * track.clientWidth,
        behavior: "smooth"
      });
      index = i;
      setActiveSlide();
    }

    function setActiveSlide() {
      dots.forEach(dot => dot.classList.remove("active"));
      if (dots[index]) dots[index].classList.add("active");
    }

    function startAuto() {
      autoInterval = setInterval(() => {
        index = (index + 1) % slides.length;
        goToSlide(index);
      }, 7000);
    }

    function resetAuto() {
      clearInterval(autoInterval);
      startAuto();
    }

    startAuto();

    track.addEventListener("scroll", () => {
      const slideWidth = track.clientWidth;
      const newIndex = Math.round(track.scrollLeft / slideWidth);
      if (newIndex !== index) {
        index = newIndex;
        setActiveSlide();
      }
    });
  }

  updateCartCount();
});

function updateCartCount() {
  let cart = JSON.parse(localStorage.getItem("cart")) || [];
  let count = 0;
  
  cart.forEach(item => {
    count += item.quantity;
  });

  let cartSpan = document.querySelector(".cart-count");
  if (cartSpan) {
    cartSpan.innerText = count;
  }
}

function addToCart(id, name, price, image = "") {
  if (!isLoggedIn) {
    alert("Please login to add items to cart");
    window.location.href = "/login";
    return;
  }

  let cart = JSON.parse(localStorage.getItem("cart")) || [];
  const existing = cart.find(item => item.id === id);

  if (existing) {
    existing.quantity += 1;
  } else {
    cart.push({
      id,
      name,
      price,
      image,
      quantity: 1
    });
  }

  localStorage.setItem("cart", JSON.stringify(cart));
  showToast(name + " added to cart!");
  updateCartCount();
}

function showToast(message) {
  let toast = document.getElementById("cart-toast");

  if (!toast) {
    toast = document.createElement("div");
    toast.id = "cart-toast";

    toast.style.position = "fixed";
    toast.style.bottom = "30px";
    toast.style.right = "30px";
    toast.style.background = "#da627d";
    toast.style.color = "white";
    toast.style.padding = "14px 22px";
    toast.style.borderRadius = "8px";
    toast.style.fontSize = "14px";
    toast.style.fontWeight = "600";
    toast.style.zIndex = "99999";
    toast.style.boxShadow = "0 4px 16px rgba(0,0,0,0.15)";
    toast.style.transition = "opacity 0.4s";

    document.body.appendChild(toast);
  }

  toast.innerText = message;
  toast.style.opacity = "1";

  setTimeout(() => {
    toast.style.opacity = "0";
  }, 2500);
}

function searchProducts() {
  const input = document.getElementById("searchInput");
  if (!input) return;

  const value = input.value.toLowerCase().trim();
  const products = document.querySelectorAll(".product");

  products.forEach(product => {
    const name = (product.getAttribute("data-name") || "").toLowerCase();

    if (!value || name.includes(value)) {
      product.style.display = "block";
    } else {
      product.style.display = "none";
    }
  });
}