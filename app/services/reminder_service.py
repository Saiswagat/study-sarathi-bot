from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import asyncio

scheduler = BackgroundScheduler()
scheduler.start()

def schedule_reminder(bot, user_id, delay_seconds=60):
    run_time = datetime.now() + timedelta(seconds=delay_seconds)

    scheduler.add_job(
        send_reminder,
        "date",
        run_date=run_time,
        args=[bot, user_id]
    )

def send_reminder(bot, user_id):
    asyncio.run(send_async(bot, user_id))

async def send_async(bot, user_id):
    await bot.send_message(
        chat_id=user_id,
        text="📚 Time to revise your weak topics!"
    )