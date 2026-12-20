
document.addEventListener("change", function (e) {
  const campo = e.target.closest("input[data-autosubmit]");
  if (campo && campo.files.length > 0) {
    campo.form.submit();
  }
});


document.addEventListener("click", function (e) {
  const seta = e.target.closest("[data-carrossel-prev], [data-carrossel-next]");
  if (!seta) return;

  const carrossel = seta.closest("[data-carrossel]");
  const faixa = carrossel.querySelector("[data-carrossel-faixa]");
  const passo = faixa.clientWidth * 0.8;
  const direcao = seta.hasAttribute("data-carrossel-next") ? 1 : -1;
  faixa.scrollBy({ left: direcao * passo, behavior: "smooth" });
});