# BLS Spain Visa Alert Bot 🇪🇸

Bot Telegram qui notifie dès qu'un créneau de visa Espagne est disponible sur BLS Algérie.

## Structure
```
bls-bot/
├── bot.py          # Bot Telegram + scheduler
├── scraper.py      # Scraper BLS
├── requirements.txt
└── render.yaml     # Config Render
```

## Déploiement sur Render

### 1. Push sur GitHub
```bash
git init
git add .
git commit -m "init bls bot"
git remote add origin https://github.com/TON_USERNAME/bls-bot.git
git push -u origin main
```

### 2. Créer le service sur Render
1. Va sur render.com → New → Web Service
2. Connecte ton repo GitHub
3. Type : **Background Worker**
4. Build command : `pip install -r requirements.txt`
5. Start command : `python bot.py`

### 3. Ajouter le token en variable d'environnement
- Dans Render → Environment → Add Variable
- Key : `TELEGRAM_TOKEN`
- Value : ton token BotFather

### 4. Deploy !

## Commandes du bot
- `/start` — Présentation
- `/subscribe` — S'abonner (Alger + Oran)
- `/subscribe alger` — Alger seulement
- `/subscribe oran` — Oran seulement
- `/unsubscribe` — Se désabonner
- `/status` — Vérifier manuellement

## Notes
- Le bot vérifie toutes les 60 secondes
- Les créneaux BLS ouvrent à 18h00 chaque jour
- Ajuste `APPOINTMENT_KEYWORDS` dans scraper.py si le site change de structure
