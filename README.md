# Edite vídeos para o YouTube com o Claude Code

Você entrega o vídeo gravado. O Claude corta os silêncios, limpa a voz, faz a legenda, cria animações, miniaturas, título e descrição. **Você revisa antes do vídeo final.**

É o processo que uso no meu canal, e não precisa saber programar.

## Como funciona a edição

```mermaid
flowchart TD
    A["🎥 Você entrega o vídeo gravado"] --> B["✂️ Corta os silêncios e limpa a voz"]
    B --> C["💬 Transcreve e cria a legenda"]
    C --> D["🎨 Cria animações, miniaturas, título e descrição"]
    D --> E["🎬 Monta o rascunho com música e efeitos"]
    E --> F{"👀 Você aprova?"}
    F -- "Quero ajustes" --> E
    F -- "Sim" --> G["✅ Gera e confere o vídeo final"]
    G --> H["📱 Sugere Shorts"]
    style A fill:#F97316,stroke:#F97316,color:#0B0F19
    style F fill:#F97316,stroke:#F97316,color:#0B0F19
```

Em laranja está a sua parte. O resto o Claude faz.

1. **Áudio:** remove as pausas e o ruído, e ajusta o volume da voz.
2. **Legenda:** transcreve a fala no seu próprio computador.
3. **Criação:** faz animações que acompanham o que você diz, duas opções de miniatura, título e descrição.
4. **Rascunho:** junta tudo para você assistir e pedir ajustes com as suas palavras.
5. **Vídeo final:** depois da sua aprovação, exporta em 1080p e confere o resultado.
6. **Shorts:** sugere os melhores trechos, e você escolhe quais produzir.

**Você decide:** só os silêncios são cortados automaticamente. Para cortar uma fala ou baixar um arquivo, o Claude pede sua autorização.

## Instale

Você precisa de um computador com Windows e do [Claude Code](https://claude.com/claude-code).

1. Nesta página, clique em **Code > Download ZIP** e extraia em uma pasta de caminho curto, como `C:\dev`.
2. Abra o Claude Code na pasta extraída, aquela em que aparece o arquivo `README.md`.
3. Cole esta mensagem:

```text
Prepare este computador para usar a skill produzir-video e instale o que faltar. Depois, adapte o estúdio ao meu canal: pergunte meu nome, tema, público, tom de voz, LinkedIn e e-mail de contato, e atualize CLAUDE.md, canal.md, modelo_descricao.md e contato.local.md.
```

O Claude verifica o que falta, pede sua autorização e guia a instalação. Se ele pedir para reabrir o programa, reabra na mesma pasta e cole a mensagem de novo. Responda também às perguntas sobre o canal: sem isso, as descrições saem com o **meu** nome e LinkedIn.

## Edite seu primeiro vídeo

Cole esta mensagem, trocando o nome do projeto e o caminho do vídeo:

```text
Crie o projeto meu_video com o arquivo C:\Videos\gravacao.mp4 e produza com a skill produzir-video.
```

O resultado fica em `vinicius_tec\meu_video\output`: vídeo, legenda, miniaturas e texto para publicar.

Em alguns momentos, o Claude pede para abrir uma conversa nova e colar uma frase. É normal: ele continua de onde parou. Se aparecer um erro, cole a mensagem no Claude e peça ajuda.

## Saiba mais

Agentes, comandos e estrutura das pastas: [Como o estúdio funciona](vinicius_tec/recursos/documentos/como_funciona.md).

## Licença

Você pode usar, adaptar e compartilhar o código e os documentos pela [licença MIT](LICENSE). As miniaturas com a minha imagem são só exemplos e não estão incluídas nela. As fontes, o GSAP e o modelo de rosto YuNet pertencem aos seus autores e seguem as próprias licenças.
