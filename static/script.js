// script.js
function selectPlan(planName) {
  // Tampilkan notifikasi ke pengguna
  alert(`Your on ${planName} plan!`);

  // Atau ubah tampilan saat dipilih
  const plans = document.querySelectorAll(".plan");
  plans.forEach((p) => p.classList.remove("active"));

  const selected = [...plans].find((p) =>
    p.querySelector("h3").textContent.includes(planName)
  );
  if (selected) selected.classList.add("active");
}
