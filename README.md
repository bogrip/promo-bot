# Промо-бот

## Запуск
1. У Telegram напишіть @BotFather: /newbot. Збережіть токен і нікому його не надсилайте.
2. Створіть канал і додайте бота адміністратором із правом публікації.
3. На github.com створіть репозиторій (Public, тоді запуски безкоштовні).
4. Add file -> Create new file: bot.py та requirements.txt (вставте вміст).
   Так само створіть файл з назвою .github/workflows/promo.yml.
5. Settings -> Secrets and variables -> Actions -> New repository secret:
   BOT_TOKEN, CHAT_ID (наприклад @my_promo_channel).
   SKIPPED_CHAT_ID (необов'язково): приватний канал для відсіяного.
6. Actions -> promo-bot -> Run workflow.

## Що публікується
- усі розіграші та конкурси;
- вигода від 25% (з позначкою "ціну не перевірено");
- безкоштовне, 1+1, подарунки;
- товар дня, якщо знижка від 25% або не вказана.

Ціни в інших магазинах бот поки не порівнює.
