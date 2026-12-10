# Servidor del bot de Telegram

El bot oficial [@WaveNotificationBot](https://t.me/WaveNotificationBot) corre en un Cloudflare Worker
(`worker.js`). La app (`celular.py`) nunca ve el token del bot: cada instalación se registra, recibe una llave
propia y se vincula mandándole al bot un código de 6 letras. Los avisos se reenvían a Telegram y no se guardan.

## Publicar

```bash
npx wrangler login
npx wrangler kv namespace create DATOS     # poné el id en wrangler.toml (una sola vez)
npx wrangler secret put BOT_TOKEN          # el token de @BotFather (una sola vez, o al cambiarlo)
python generar_imagenes.py                 # GIF y foto de perfil de Wave (necesita ffmpeg)
python stickers.py                         # stickers de Wave para los avisos (necesita ffmpeg con libvpx-vp9)
npx wrangler deploy
curl https://wavemascot.wavemascot.workers.dev/setup   # webhook, descripción, comandos y foto
```

`/setup` se puede llamar las veces que haga falta; la foto de perfil solo se vuelve a subir si cambia
`FOTO_VERSION` en `worker.js`. La imagen que se ve en el chat vacío (`publico/img/descripcion.gif`) no se puede
cambiar por la API: va con `/setdescriptionpic` en @BotFather.

## Todo gratis

Los avisos y los permisos por Telegram son gratis para todos. La 1.3.0 tenía un plan **Pro** pago (Telegram Stars) que
se sacó en la 1.3.1. Para que las instalaciones 1.3.0 no muestren candados, `/v1/estado` y `/v1/planes` siguen
contestando `cobrando: false` y un plan `libre`, y los comandos viejos `/pro`, `/paysupport` y `/terms` responden que
ya no hace falta ningún plan. Después de deployar, abrir `/setup` para que el menú del bot quede con `/help` y `/stop`.

## Probar en local

Con un `.dev.vars` (no se sube al repo) que tenga `BOT_TOKEN="falso"` y `TELEGRAM_FALSO="1"`:
`npx wrangler dev --local --port 8799`. Con `TELEGRAM_FALSO` no sale nada a Telegram: lo que mandaría el bot queda en
el log de wrangler.

## Mensaje en vivo y stickers

- `POST /v1/envivo` `{texto, id?, anterior?}`: con `id` edita ese mensaje (en silencio); sin `id`, o si Telegram ya no
  deja editarlo, manda uno nuevo en silencio, lo fija y borra `anterior`. El id lo recuerda la app
  (`celular-envivo.json`), así no se gasta ninguna escritura de KV: el plan gratis permite 1.000 por día.
- `POST /v1/aviso` acepta `sticker: "<color>-<estado>"` (listo, error o limite): el sticker va primero, en silencio, y
  el texto atrás. Los stickers de video no se pueden mandar por enlace: el Worker sube el `.webm` de
  `publico/stickers` la primera vez y guarda el `file_id` en `stk:<nombre>`.
- Para probar que se rehace un mensaje en vivo que ya no se puede editar: `TELEGRAM_FALSO="editar-falla"`.
