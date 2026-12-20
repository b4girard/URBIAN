document.addEventListener("DOMContentLoaded", function () {
    const caixa = document.getElementById("chat");
    if (!caixa) return;

    const lista = document.getElementById("chat-mensagens");
    const rolar = () => { lista.scrollTop = lista.scrollHeight; };
    rolar();

    // Conversa encerrada: só histórico, sem WebSocket
    if (caixa.dataset.aberta !== "1") return;

    const form = document.getElementById("chat-form");
    const campo = document.getElementById("chat-texto");
    const status = document.getElementById("chat-status");
    const caixaProposta = document.getElementById("chat-propor");

    function adicionar(m) {
        const vazio = document.getElementById("chat-vazio");
        if (vazio) vazio.remove();

        const msg = document.createElement("div");
        msg.className = "chat__msg" + (m.minha ? " chat__msg--minha" : "");

        const autor = document.createElement("span");
        autor.className = "chat__autor";
        autor.textContent = m.autor_nome;

        const texto = document.createElement("p");
        texto.className = "chat__texto";
        texto.textContent = m.texto;   // textContent: nunca interpreta HTML

        const hora = document.createElement("span");
        hora.className = "chat__hora";
        hora.textContent = m.hora;

        msg.append(autor, texto, hora);
        lista.appendChild(msg);
        rolar();
    }

    // Cartão de agendamento: o servidor devolve o HTML já pronto para quem está vendo
    async function atualizarCartao(id) {
        const resposta = await fetch(`/agenda/proposta/${id}/cartao/`, { credentials: "same-origin" });
        if (!resposta.ok) return;

        const molde = document.createElement("div");
        molde.innerHTML = (await resposta.text()).trim();
        const novo = molde.firstElementChild;
        if (!novo) return;

        const vazio = document.getElementById("chat-vazio");
        if (vazio) vazio.remove();

        const antigo = document.getElementById(`proposta-${id}`);
        if (antigo) {
            antigo.replaceWith(novo);
        } else {
            lista.appendChild(novo);
        }

        // O prestador só pode propor de novo quando não há proposta aguardando
        if (caixaProposta) {
            caixaProposta.hidden = !!lista.querySelector('.agenda-card[data-status="pendente"]');
        }
        rolar();
    }

    const protocolo = location.protocol === "https:" ? "wss" : "ws";
    const url = `${protocolo}://${location.host}/ws/chat/${caixa.dataset.conversa}/`;
    let socket = null;
    let tentativas = 0;

    function conectar() {
        socket = new WebSocket(url);

        socket.onopen = function () {
            tentativas = 0;
            status.textContent = "";
        };

        socket.onmessage = function (evento) {
            const dados = JSON.parse(evento.data);
            if (dados.tipo === "mensagem") {
                adicionar(dados);
            } else if (dados.tipo === "agenda") {
                atualizarCartao(dados.proposta_id);
            } else if (dados.tipo === "erro") {
                status.textContent = dados.texto;
                campo.disabled = true;
            }
        };

        socket.onclose = function (evento) {
            if (evento.code === 4403) {
                status.textContent = "Você não tem acesso a esta conversa.";
                campo.disabled = true;
                return;
            }
            status.textContent = "Reconectando...";
            tentativas += 1;
            setTimeout(conectar, Math.min(1000 * tentativas, 5000));
        };
    }

    conectar();

    function enviar() {
        const texto = campo.value.trim();
        if (!texto) return;

        if (!socket || socket.readyState !== WebSocket.OPEN) {
            status.textContent = "Sem conexão. Aguarde a reconexão e tente de novo.";
            return;
        }

        socket.send(JSON.stringify({ texto: texto }));
        campo.value = "";
    }

    form.addEventListener("submit", function (e) {
        e.preventDefault();
        enviar();
    });

    campo.addEventListener("keydown", function (e) {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            enviar();
        }
    });
});