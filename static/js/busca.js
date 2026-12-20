function normalizar(texto) {
  return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

document.addEventListener("input", function (e) {
  const campo = e.target.closest("[data-busca-tabela]");
  if (!campo) return;

  const tabela = document.getElementById(campo.dataset.buscaTabela);
  if (!tabela) return;

  const termo = normalizar(campo.value.trim());
  const corpo = tabela.tBodies[0];
  let total = 0;
  let visiveis = 0;

  corpo.querySelectorAll("tr").forEach((linha) => {
    if (linha.classList.contains("busca-sem-resultado")) return;
    if (linha.querySelector("td[colspan]")) return;

    total++;


    const texto = Array.from(linha.cells)
      .filter((celula) => !celula.querySelector("button, a.btn"))
      .map((celula) => celula.textContent)
      .join(" ");

    const combina = normalizar(texto).includes(termo);
    linha.style.display = combina ? "" : "none";
    if (combina) visiveis++;
  });

  let aviso = corpo.querySelector(".busca-sem-resultado");
  if (!aviso) {
    aviso = document.createElement("tr");
    aviso.className = "busca-sem-resultado";
    const celula = document.createElement("td");
    celula.colSpan = tabela.querySelectorAll("thead th").length;
    celula.textContent = "Nenhum resultado encontrado.";
    aviso.appendChild(celula);
    corpo.appendChild(aviso);
  }
  aviso.style.display = total > 0 && visiveis === 0 ? "" : "none";
});