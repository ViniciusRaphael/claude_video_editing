# Edite vídeos para o YouTube com o Claude Code

Você entrega o vídeo gravado. O Claude corta os silêncios, limpa a voz, faz a legenda, cria animações, miniaturas, título e descrição. **Você revisa antes do vídeo final.**

É o processo que uso no meu canal. Não precisa saber programar: basta seguir os passos abaixo.

## Do que você precisa

- Um computador com **Windows**
- O **[Claude Code](https://claude.com/claude-code)** instalado e uma conta com acesso a ele
- Um vídeo gravado em **.mp4**, com você falando em português

## Instale (só na primeira vez)

**1. Instale os programas.** Abra o menu Iniciar, digite `PowerShell`, aperte Enter e cole uma linha de cada vez:

```powershell
winget install Git.Git
```

```powershell
winget install Python.Python.3.11
```

```powershell
winget install OpenJS.NodeJS.LTS
```

```powershell
winget install Gyan.FFmpeg
```

Quando terminar, **feche o PowerShell**.

**2. Baixe este projeto.** No alto desta página, clique em **Code > Download ZIP**. Extraia em uma pasta de caminho curto, como `C:\dev`.

**3. Prepare o projeto.** Abra a pasta extraída, aquela em que aparece o arquivo `README.md`. Clique na barra de endereço da janela, digite `powershell` e aperte Enter. Cole:

```powershell
powershell -ExecutionPolicy Bypass -File .claude\skills\produzir-video\scripts\instalar.ps1
```

Espere aparecer **"Pronto"**. Se faltar algum programa, a mensagem diz qual instalar.

**4. Deixe com a cara do seu canal.** Na mesma janela, digite `claude` e aperte Enter. Depois cole:

```text
Adapte este estúdio ao meu canal. Pergunte meu nome, o tema do canal, o público, o tom de voz, meu LinkedIn e meu e-mail de contato. Depois atualize CLAUDE.md, canal.md e modelo_descricao.md, e crie o contato.local.md.
```

Não pule este passo: sem ele, as descrições saem com o **meu** nome e o **meu** LinkedIn.

## Edite um vídeo

**1.** Abra o Claude Code na pasta do projeto, como no passo 4, e cole a mensagem abaixo. Troque o nome e o caminho pelos seus:

```text
Crie o projeto meu_video com o arquivo C:\Videos\gravacao.mp4 e produza com a skill produzir-video.
```

No nome do projeto, use só letras sem acento, números e `_`.

**2.** Responda às perguntas do Claude. Ele pede autorização antes de baixar arquivos e nunca corta uma fala sem você aprovar.

**3.** Quando o rascunho estiver pronto, o Claude mostra como abrir. Assista e peça ajustes com as suas palavras, por exemplo: "troque a cena do minuto 2".

**4.** Aprovou? O vídeo final, a legenda, as miniaturas e o texto para publicar ficam em `vinicius_tec\meu_video\output`.

Em alguns momentos, o Claude pede para abrir uma conversa nova e colar uma frase. É normal: isso economiza o seu uso, e ele continua de onde parou.

## Se algo der errado

| Problema | O que fazer |
|---|---|
| "Filename too long" ou erro ao extrair | Use uma pasta mais curta, como `C:\dev` |
| Um programa "não é reconhecido" | Feche o PowerShell, abra de novo e tente outra vez |
| A primeira legenda demora | O modelo de transcrição (cerca de 480 MB) é baixado na primeira vez |
| As cenas 3D não funcionam | Elas dependem da skill `motion-reel`, instalada à parte. Peça ao Claude para seguir sem 3D |
| Você não sabe em que etapa está | No Claude Code, digite `/status-video meu_video` |
| Outro erro | Copie a mensagem, cole no Claude Code e peça ajuda |

## Quer saber mais?

Os agentes, os comandos e a estrutura das pastas estão em [Como o estúdio funciona](vinicius_tec/recursos/documentos/como_funciona.md).

## Licença

Você pode usar, adaptar e compartilhar o código e os documentos pela [licença MIT](LICENSE). As miniaturas com a minha imagem são só exemplos e não estão incluídas nela. As fontes, o GSAP e o modelo de rosto YuNet pertencem aos seus autores e seguem as próprias licenças.
