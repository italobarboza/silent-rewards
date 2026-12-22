# Silent Rewards for Twitch & Kick

[English](#english) · [Português (Brasil)](#português-brasil)

## English

Firefox extension (140+) that removes channel reward redemptions from **Twitch** and **Kick** chat. Your own redemptions are hidden too, unless you choose to show them in the options.

### Try it locally

1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on…** and select `manifest.json`.
3. For the options: `about:addons` → Silent Rewards → **Preferences**.

### Debug mode

Enable it in the options to see the notice “Reward from {user} silenced” in place of each hidden redemption. Use it to confirm that the extension is working.

### Languages

English (default), Portuguese (Brazil), Spanish, French, German, Russian, Japanese and Simplified Chinese. The strings are in `_locales/`.

### Tests

Requires Python 3 with `selenium`. Opens a headless Firefox with a temporary profile:

    python3 test/run.py

### Packaging

    mkdir -p dist && zip -r dist/silent-rewards-1.0.2.zip manifest.json LICENSE _locales src icons

### If a site changes its layout

The selectors are in `src/content/twitch.js` and `src/content/kick.js`.

### Issues and suggestions

Open an issue at <https://github.com/italobarboza/silent-rewards/issues>.

### License

[MIT](LICENSE) © Ítalo Barboza

---

## Português (Brasil)

Extensão para Firefox (140+) que remove do chat da **Twitch** e do **Kick** os resgates de recompensas. Os seus próprios resgates também são ocultados, a menos que você escolha exibi-los nas opções.

### Testar localmente

1. Abra `about:debugging#/runtime/this-firefox`.
2. Clique em **Carregar extensão temporária…** e escolha o `manifest.json`.
3. Para as opções: `about:addons` → Silent Rewards → **Preferências**.

### Modo de debug

Ative-o nas opções para ver o aviso “Recompensa de {usuário} silenciada” no lugar de cada resgate oculto. Serve para confirmar que a extensão está funcionando.

### Idiomas

Português (Brasil), inglês (padrão), espanhol, francês, alemão, russo, japonês e chinês simplificado. Os textos ficam em `_locales/`.

### Testes

Requer Python 3 com `selenium`. Abre um Firefox headless com perfil temporário:

    python3 test/run.py

### Empacotar

    mkdir -p dist && zip -r dist/silent-rewards-1.0.2.zip manifest.json LICENSE _locales src icons

### Se um site mudar o layout

Os seletores ficam em `src/content/twitch.js` e `src/content/kick.js`.

### Problemas e sugestões

Abra uma issue em <https://github.com/italobarboza/silent-rewards/issues>.

### Licença

[MIT](LICENSE) © Ítalo Barboza
