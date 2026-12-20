
const mascaras = {
    cpf: {
        limite: 11,
        formatar: (v) => {
            v = v.replace(/^(\d{3})(\d)/, "$1.$2");
            v = v.replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3");
            v = v.replace(/^(\d{3})\.(\d{3})\.(\d{3})(\d)/, "$1.$2.$3-$4");
            return v;
        }
    },

    cnpj: {
        limite: 14,
        formatar: (v) => {
            v = v.replace(/^(\d{2})(\d)/, "$1.$2");
            v = v.replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3");
            v = v.replace(/\.(\d{3})(\d)/, ".$1/$2");
            v = v.replace(/(\d{4})(\d)/, "$1-$2");
            return v;
        }
    },

    telefone: {
        limite: 11,
        formatar: (v) => {
            v = v.replace(/^(\d{2})(\d)/, "($1) $2");

            if (v.replace(/\D/g, "").length > 10) {
                v = v.replace(/(\d{5})(\d)/, "$1-$2");
            } else {
                v = v.replace(/(\d{4})(\d)/, "$1-$2");
            }

            return v;
        }
    },

    cep: {
        limite: 8,
        formatar: (v) => v.replace(/^(\d{5})(\d)/, "$1-$2")
    }
};

function aplicarMascara(input, tipo) {
    const mascara = mascaras[tipo];
    if (!mascara) return;

    input.setAttribute("inputmode", "numeric");
    input.setAttribute("maxlength", {
        cpf: 14,
        cnpj: 18,
        telefone: 15,
        cep: 9
    }[tipo]);

    const digitos = input.value.replace(/\D/g, "").slice(0, mascara.limite);
    input.value = mascara.formatar(digitos);
}

function identificarMascara(input) {
    const nome = input.name || input.id || "";

    if (nome.includes("cpf")) return "cpf";
    if (nome.includes("cnpj")) return "cnpj";
    if (nome.includes("telefone")) return "telefone";
    if (nome.includes("cep")) return "cep";

    return null;
}

// Aplica também aos campos que já existem na página.
document.querySelectorAll("input").forEach((input) => {
    const tipo = identificarMascara(input);
    if (tipo) aplicarMascara(input, tipo);
});

// Detecta digitação, correção e colagem, inclusive em campos
// adicionados posteriormente aos dashboards.
document.addEventListener("input", (event) => {
    const input = event.target;

    if (!(input instanceof HTMLInputElement)) return;

    const tipo = identificarMascara(input);
    if (tipo) aplicarMascara(input, tipo);
});
