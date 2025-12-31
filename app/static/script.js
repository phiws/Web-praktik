let selectedProductId = null;

// ===============================
// BUY OPTIONS POPUP
// ===============================
function openBuyOptions(productId) {
  selectedProductId = productId;

  const popup = document.getElementById("buyOptions");
  popup.style.display = "flex";

  const btnAdd = document.getElementById("btnAdd");
  const btnBuy = document.getElementById("btnBuy");

  // Reset event (anti dobel)
  btnAdd.onclick = null;
  btnBuy.onclick = null;

  // ===============================
  // TAMBAH KE KERANJANG
  // ===============================
  btnAdd.onclick = async function () {
    const res = await fetch("/add_to_cart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ product_id: selectedProductId }),
    });

    const data = await res.json();

    if (data.success) {
      const cartCountEl = document.getElementById("cartCount");
      if (cartCountEl) {
        cartCountEl.innerText = data.cartCount;
      }
      alert("Produk ditambahkan ke keranjang");
      closeBuyOptions();
    } else {
      alert(data.message || "Gagal menambahkan produk");
    }
  };

  // ===============================
  // BELI LANGSUNG
  // ===============================
  btnBuy.onclick = function () {
    window.location.href = "/checkout?product_id=" + selectedProductId;
  };
}

function closeBuyOptions() {
  document.getElementById("buyOptions").style.display = "none";
}

// ===============================
// DATA GAMBAR PRODUK
// ===============================
const productImages = {
  1: [
    "https://i.pinimg.com/736x/6f/e2/0d/6fe20d07382006f071d0fe6572d701b2.jpg",
    "https://scyrox.com/cdn/shop/files/20240824154550.png?v=1724485566&width=1800",
  ],
  2: [
    "https://pbs.twimg.com/media/G1SlY-SXcAIw2wK?format=jpg&name=large",
    "https://www.maxgaming.com/bilder/artiklar/zoom/35783_3.jpg",
  ],
  3: [
    "https://iqunix.com/cdn/shop/files/20250509-161244.jpg",
    "https://iqunix.com/cdn/shop/files/20250509-161331.jpg",
  ],
  4: [
    "https://i.pinimg.com/1200x/df/ff/19/dfff194b924d1a3d945f4780046f6a8d.jpg",
    "https://csi-zone.id/cdn/shop/files/5_192eecdd-cd98-4f35-b95e-e209020d9009.png",
  ],
  12: [
    "https://www.eweadn.com/cdn/shop/files/031189cef63b4cc6f3f23aabb915349b.png?v=1749436278",
    "https://www.eweadn.com/cdn/shop/files/S9_3de9224e-0c81-4749-bf81-c3bf2e7b3ffe.png",
  ],
  13: [
    "https://down-id.img.susercontent.com/file/id-11134207-7rbk4-m8egfafons41b0.webp",
    "https://down-id.img.susercontent.com/file/id-11134207-7rbke-m8egfafop6ohe4.webp",
  ],
  14: [
    "https://11908051.s21i.faiusr.com/2/3/ABUIABACGAAgjoXrtgYo2pGUKDDcCzjcCw.jpg",
    "https://11908051.s21i.faiusr.com/2/3/ABUIABACGAAgjoXrtgYo8OfeugUw3As43As.jpg",
  ],
  15: [
    "https://pressplayid.com/cdn/shop/files/5.jpg",
    "https://pressplayid.com/cdn/shop/files/4.jpg",
  ],
  16: [
    "https://csi-zone.id/cdn/shop/files/wyvern.png",
    "https://csi-zone.id/cdn/shop/files/2_105a8799-d048-48d9-ae9c-e15ec4987ac0.png",
  ],
  17: [
    "https://i.pinimg.com/736x/b6/f3/1d/b6f31da54967786e824e5956e2002d71.jpg",
    "https://i.pinimg.com/736x/39/7e/bd/397ebd1a83a12597f027ee53b140c107.jpg",
  ],
  18: [
    "https://madlionskeyboard.com/wp-content/uploads/2024/11/07-2.jpg",
    "https://madlionskeyboard.com/wp-content/uploads/2024/11/web.jpg",
  ],
  19: [
    "https://csi-zone.id/cdn/shop/files/908bf82e-d705-4d8c-849a-7e8012e45464.jpg",
    "https://csi-zone.id/cdn/shop/files/9982cb8a-07e9-416d-b9ed-045e99e345a0.jpg",
  ],
  20: [
    "https://pressplayid.com/cdn/shop/files/Variant_2_6731e37e-8c9f-4c22-8c32-dba269459833.jpg",
    "https://pressplayid.com/cdn/shop/files/Slide_6.jpg",
  ],
};

// ===============================
// DETAIL PRODUK
// ===============================
function openProductDetail(productId) {
  fetch(`/api/product/${productId}`)
    .then((res) => res.json())
    .then((data) => {
      document.getElementById("productModal").style.display = "flex";

      document.getElementById("detailName").innerText = data.name;
      document.getElementById("detailPrice").innerText =
        "Rp " + data.price.toLocaleString("id-ID");
      document.getElementById("detailDesc").innerText =
        data.description || "Tidak ada deskripsi produk.";

      const images = productImages[productId] || [data.image];

      const mainImage = document.getElementById("mainImage");
      const thumbs = document.getElementById("thumbnailContainer");

      mainImage.src = images[0];
      thumbs.innerHTML = "";

      images.forEach((img, index) => {
        const thumb = document.createElement("img");
        thumb.src = img;

        if (index === 0) thumb.classList.add("active");

        thumb.onclick = () => {
          document
            .querySelectorAll(".thumbnail-list img")
            .forEach((t) => t.classList.remove("active"));
          thumb.classList.add("active");
          mainImage.src = img;
        };

        thumbs.appendChild(thumb);
      });
    });
}

function closeProductDetail() {
  document.getElementById("productModal").style.display = "none";
}

// ===============================
// HAPUS DARI KERANJANG
// ===============================
function removeFromCart(button) {
  const productId = button.dataset.productId;

  fetch("/remove_from_cart", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_id: productId }),
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.success) {
        location.reload();
      }
    });
}

// ===============================
// INISIALISASI EVENT LISTENERS
// ===============================
document.addEventListener("DOMContentLoaded", function () {
  // Event listener untuk tutup popup dengan klik di luar
  document.addEventListener("click", function (e) {
    const buyOptions = document.getElementById("buyOptions");
    const productModal = document.getElementById("productModal");

    if (buyOptions && e.target === buyOptions) {
      closeBuyOptions();
    }

    if (productModal && e.target === productModal) {
      closeProductDetail();
    }
  });
});

// ===============================
// FILTER KATEGORI PRODUK
// ===============================
function filterCategory(category, btn) {
  document
    .querySelectorAll(".btn-secondary")
    .forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");

  document.querySelectorAll(".product-card").forEach((card) => {
    const cardCategory = card.dataset.category;

    if (category === "all" || cardCategory === category) {
      card.style.display = "block";
    } else {
      card.style.display = "none";
    }
  });
}
