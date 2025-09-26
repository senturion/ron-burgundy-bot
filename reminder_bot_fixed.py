#!/usr/bin/env python3
"""
Telegram Reminder Bot - Fixed Version
Sends randomized gentle reminders for meditation and working out throughout the day.
"""

import asyncio
import json
import logging
import os
import random
import signal
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import requests
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, ContextTypes

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ReminderBot:
    def __init__(self, token: str, chat_id: str, config_file: str = "config.json"):
        self.token = token
        self.chat_id = chat_id
        self.config_file = Path(config_file)
        self.bot = Bot(token)
        self.running = True

        # Load or create config
        self.config = self.load_config()

    def load_config(self) -> Dict:
        """Load configuration from JSON file or create default"""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                return json.load(f)

        # Default configuration with sample messages
        default_config = {
            "topics": {
                "meditation": {
                    "active": True,
                    "messages": [
                        "Hey, meditation break?",
                        "Good time for a quick mindfulness moment if you're free",
                        "That meditation thing - now's as good a time as any",
                        "Breathing break? Your mind is probably asking for it",
                        "If you're between things, could be nice to meditate for a few",
                        "Quick zen moment? Just a thought",
                        "Mind feeling a bit scattered? Maybe time to center it",
                        "Meditation time? No pressure though",
                        "Your brain could probably use a little quiet time",
                        "How about a few minutes of just... nothing?",
                        "Meditation break - even 5 minutes counts",
                        "Time to check in with yourself maybe?",
                        "Quick mental reset? Might be worth it",
                        "Feeling like sitting quietly for a bit?",
                        "Your thoughts could probably use some organizing",
                        "Meditation moment? Just saying"
                    ]
                },
                "workout": {
                    "active": True,
                    "messages": [
                        "Good time to move around a bit if you're free",
                        "Stretch break? Your back is probably asking for it",
                        "How about getting the blood flowing a little?",
                        "Your body's been sitting there for a while - maybe move it?",
                        "Quick workout? Even jumping jacks count",
                        "Time to remind your muscles they exist",
                        "Exercise break - your future self will thank you",
                        "Feeling like moving around? Just a suggestion",
                        "Your joints are probably getting a bit stiff there",
                        "How about we get that heart rate up for a few?",
                        "Movement time? Your circulation could use it",
                        "Quick sweat session? Or just some stretches",
                        "Your muscles are probably wondering what happened",
                        "Time to shake off the sitting blues",
                        "Exercise moment? Even a walk counts",
                        "Your body's been patient - maybe give it some attention?"
                    ]
                }
            },
            "last_reminder_times": {},
            "daily_reminder_count": 0,
            "max_daily_reminders": 4,
            "min_daily_reminders": 2,
            "reminder_window_start": "08:00",
            "reminder_window_end": "21:00"
        }

        self.save_config(default_config)
        return default_config

    def save_config(self, config: Optional[Dict] = None):
        """Save configuration to JSON file"""
        if config is None:
            config = self.config

        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)

    async def cmd_add(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Add a new message to a topic"""
        if len(context.args) < 2:
            await update.message.reply_text("Whoa there, sport! Usage: /add [topic] [message] - Stay classy!")
            return

        topic = context.args[0]
        message = " ".join(context.args[1:])

        if topic not in self.config["topics"]:
            await update.message.reply_text(f"Topic '{topic}' doesn't exist. Use /new to create it first.")
            return

        self.config["topics"][topic]["messages"].append(message)
        self.save_config()

        await update.message.reply_text(f"Sweet Lincoln's mullet! Message added to '{topic}' topic! That's what I call pure class!")

    async def cmd_new(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Create a new reminder topic"""
        if len(context.args) != 1:
            await update.message.reply_text("Usage: /new [topic]")
            return

        topic = context.args[0]

        if topic in self.config["topics"]:
            await update.message.reply_text(f"Topic '{topic}' already exists.")
            return

        self.config["topics"][topic] = {
            "active": True,
            "messages": []
        }
        self.save_config()

        await update.message.reply_text(f"Created new topic '{topic}'. Add messages with /add {topic} [message]")

    async def cmd_list(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """List all topics and their messages"""
        if not self.config["topics"]:
            await update.message.reply_text("No topics configured.")
            return

        response = "**Topics and Messages:**\\n\\n"

        for topic, data in self.config["topics"].items():
            status = "✅" if data["active"] else "⏸️"
            response += f"{status} **{topic}** ({len(data['messages'])} messages)\\n"

            for i, msg in enumerate(data["messages"][:3], 1):
                response += f"  {i}. {msg}\\n"

            if len(data["messages"]) > 3:
                response += f"  ... and {len(data['messages']) - 3} more\\n"

            response += "\\n"

        await update.message.reply_text(response, parse_mode='Markdown')

    async def cmd_pause(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Pause reminders for a topic"""
        if len(context.args) != 1:
            await update.message.reply_text("Usage: /pause [topic]")
            return

        topic = context.args[0]

        if topic not in self.config["topics"]:
            await update.message.reply_text(f"Topic '{topic}' doesn't exist.")
            return

        self.config["topics"][topic]["active"] = False
        self.save_config()

        await update.message.reply_text(f"Paused reminders for '{topic}'.")

    async def cmd_resume(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Resume reminders for a topic"""
        if len(context.args) != 1:
            await update.message.reply_text("Usage: /resume [topic]")
            return

        topic = context.args[0]

        if topic not in self.config["topics"]:
            await update.message.reply_text(f"Topic '{topic}' doesn't exist.")
            return

        self.config["topics"][topic]["active"] = True
        self.save_config()

        await update.message.reply_text(f"Resumed reminders for '{topic}'.")

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show status of all topics"""
        if not self.config["topics"]:
            await update.message.reply_text("No topics configured.")
            return

        active_topics = []
        paused_topics = []

        for topic, data in self.config["topics"].items():
            if data["active"]:
                active_topics.append(f"• {topic} ({len(data['messages'])} messages)")
            else:
                paused_topics.append(f"• {topic} ({len(data['messages'])} messages)")

        response = "**Reminder Status:**\\n\\n"

        if active_topics:
            response += "**Active Topics:**\\n" + "\\n".join(active_topics) + "\\n\\n"

        if paused_topics:
            response += "**Paused Topics:**\\n" + "\\n".join(paused_topics) + "\\n\\n"

        response += f"Daily reminders: {self.config['daily_reminder_count']}/{self.config['max_daily_reminders']}\\n"
        response += f"Window: {self.config['reminder_window_start']} - {self.config['reminder_window_end']}"

        await update.message.reply_text(response, parse_mode='Markdown')

    async def cmd_test(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Send a test reminder from a topic"""
        if len(context.args) != 1:
            await update.message.reply_text("Usage: /test [topic]")
            return

        topic = context.args[0]

        if topic not in self.config["topics"]:
            await update.message.reply_text(f"Topic '{topic}' doesn't exist.")
            return

        messages = self.config["topics"][topic]["messages"]
        if not messages:
            await update.message.reply_text(f"No messages configured for '{topic}'.")
            return

        test_message = random.choice(messages)
        await update.message.reply_text(f"**Test reminder ({topic}):**\\n{test_message}", parse_mode='Markdown')

    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show help message"""
        help_text = """
**Reminder Bot Commands:**

/add [topic] [message] - Add new message to a topic
/new [topic] - Create new reminder topic
/list - Show all topics and their messages
/pause [topic] - Disable a topic temporarily
/resume [topic] - Re-enable a topic
/status - Show active/paused topics
/test [topic] - Send a test reminder from that topic

**Activity Tracking:**
/done [topic] - Log completed activity
/progress - Show today's progress with visual bars
/stats - Show weekly statistics
/goals [topic] [number] - Set daily goal for topic

**Ron's Wisdom:**
/quote - Get a random Ron Burgundy quote
/quotes on/off - Enable/disable random quotes

/help - Show this help message

The bot sends 3-6 random reminders daily between 8am-9pm.
        """
        await update.message.reply_text(help_text.strip(), parse_mode='Markdown')

    async def cmd_done(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Log a completed activity"""
        if len(context.args) != 1:
            await update.message.reply_text("Whoa there, champ! Usage: /done [topic]\\nExample: /done meditation\\nStay classy!")
            return

        topic = context.args[0]
        if topic not in self.config["topics"]:
            await update.message.reply_text(f"Topic '{topic}' doesn't exist. Available topics: {', '.join(self.config['topics'].keys())}")
            return

        today = datetime.now().date().isoformat()

        # Initialize today's log if needed
        if today not in self.config["activity_log"]:
            self.config["activity_log"][today] = {}

        # Initialize topic count for today
        if topic not in self.config["activity_log"][today]:
            self.config["activity_log"][today][topic] = 0

        # Increment count
        self.config["activity_log"][today][topic] += 1
        self.save_config()

        count = self.config["activity_log"][today][topic]
        goal = self.config.get("daily_goals", {}).get(topic, 1)

        if count >= goal:
            responses = [
                f"✅ By the beard of Zeus! You crushed that {topic} goal like a champion! That's what I call staying classy! 🎉",
                f"✅ Great Odin's raven! {topic} #{count} is in the books! You're kind of a big deal! 🎉",
                f"✅ Sweet Lincoln's mullet! Goal achieved! You're like a {topic} ninja wrapped in awesome sauce! 🎉",
                f"✅ Holy schnikes! {topic} goal completed! 60% of the time, you succeed every time! 🎉",
                f"✅ Hot damn! That {topic} goal got destroyed! You're basically a wellness god walking among mortals! 🎉",
                f"✅ Sweet Baxter's ghost! {topic} #{count} crushed! You magnificent son of a gun, you did it! 🎉"
            ]
            response = random.choice(responses)
        else:
            remaining = goal - count
            responses = [
                f"✅ Well done, you magnificent bastard! {topic} #{count} down, {remaining} more to go! I'm gonna be honest with you, that smells like pure gasoline... and success!",
                f"✅ Great Caesar's ghost! {topic} #{count} complete! Only {remaining} more and you'll be legend... wait for it... ary!",
                f"✅ By the hammer of Thor! {topic} #{count} is done! {remaining} more and you'll be more badass than a unicorn riding a rainbow!",
                f"✅ Sweet mother of pearl! {topic} #{count} achieved! {remaining} to go - I'm not even mad, that's amazing!",
                f"✅ Hot damn! {topic} #{count} in the bag! {remaining} more and you'll be hotter than a fresh pair of leather pants!",
                f"✅ Well I'll be a son of a bitch! {topic} #{count} done! {remaining} to go - you beautiful, beautiful bastard!"
            ]
            response = random.choice(responses)

        await update.message.reply_text(response)

    async def cmd_progress(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show today's progress with visual bars"""
        today = datetime.now().date().isoformat()
        today_log = self.config["activity_log"].get(today, {})
        goals = self.config.get("daily_goals", {})

        response = f"🏆 **Today's Progress** • {today}\n\n"

        for topic in self.config["topics"].keys():
            completed = today_log.get(topic, 0)
            goal = goals.get(topic, 1)
            progress_ratio = min(completed / goal, 1.0) if goal > 0 else 0
            percentage = int(progress_ratio * 100)

            # Simple, clean progress bar
            if percentage == 100:
                bar = "██████████"
                status = "✅"
            elif percentage >= 50:
                filled = int(percentage / 10)
                bar = "█" * filled + "░" * (10 - filled)
                status = "🔄"
            else:
                filled = int(percentage / 10)
                bar = "█" * filled + "░" * (10 - filled)
                status = "⏸️"

            # Clean alignment
            topic_name = topic.title().ljust(12)
            progress_text = f"{completed}/{goal}".ljust(6)

            response += f"{status} **{topic_name}** {progress_text} {bar} **{percentage}%**\n"

        # Clean summary
        total_completed = sum(today_log.values())
        total_goals = sum(goals.values())
        overall_progress = int((total_completed / total_goals * 100)) if total_goals > 0 else 0

        response += f"\n📊 **Overall:** {total_completed}/{total_goals} • **{overall_progress}%**"

        if overall_progress == 100:
            response += "\n🎉 **LEGENDARY!** All goals crushed!"
        elif overall_progress >= 75:
            response += "\n🔥 **Almost perfect!** Stay classy!"
        elif overall_progress >= 50:
            response += "\n⚡ **Solid progress!** Keep it up!"
        else:
            response += "\n🚀 **Time to step it up, buttercup!**"

        await update.message.reply_text(response, parse_mode='Markdown')

    async def cmd_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show weekly statistics"""
        today = datetime.now().date()
        week_dates = [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]

        response = "**Holy Toledo! This Week's Legendary Stats:**\\n\\n"

        for topic in self.config["topics"].keys():
            response += f"**{topic.title()}:**\\n"
            week_total = 0

            for date in week_dates:
                count = self.config["activity_log"].get(date, {}).get(topic, 0)
                week_total += count
                day_name = datetime.fromisoformat(date).strftime("%a")

                if count > 0:
                    response += f"  {day_name}: {'✅' * count}\\n"
                else:
                    response += f"  {day_name}: ➖\\n"

            if week_total >= 7:
                response += f"  Total: {week_total} this week - Sweet mother of pearl! You're on fire! 🔥\\n\\n"
            elif week_total >= 4:
                response += f"  Total: {week_total} this week - I'm gonna be honest, that's pretty impressive! \\n\\n"
            else:
                spicy_weekly = [
                    f"  Total: {week_total} this week - Great Odin's raven, we can do better than that! \\n\\n",
                    f"  Total: {week_total} this week - Holy shit on a shingle, let's pick up the pace! \\n\\n",
                    f"  Total: {week_total} this week - Well I'll be a monkey's uncle, time to get serious! \\n\\n"
                ]
                response += random.choice(spicy_weekly)

        await update.message.reply_text(response, parse_mode='Markdown')

    async def cmd_goals(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Set daily goals for topics"""
        if len(context.args) == 0:
            # Show current goals
            goals = self.config.get("daily_goals", {})
            response = "**By the hammer of Thor! Your Legendary Daily Goals:**\\n\\n"
            for topic, goal in goals.items():
                response += f"• {topic.title()}: {goal} per day\\n"
            response += "\\nUse `/goals [topic] [number]` to change goals"
            await update.message.reply_text(response, parse_mode='Markdown')
            return

        if len(context.args) != 2:
            await update.message.reply_text("Usage: /goals [topic] [number]\\nExample: /goals meditation 2")
            return

        topic = context.args[0]
        try:
            goal = int(context.args[1])
            if goal < 0:
                raise ValueError()
        except ValueError:
            await update.message.reply_text("Goal must be a positive number")
            return

        if topic not in self.config["topics"]:
            await update.message.reply_text(f"Topic '{topic}' doesn't exist. Available topics: {', '.join(self.config['topics'].keys())}")
            return

        if "daily_goals" not in self.config:
            self.config["daily_goals"] = {}

        self.config["daily_goals"][topic] = goal
        self.save_config()

        burgundy_responses = [
            f"✅ Great Caesar's ghost! Daily {topic} goal set to {goal}! You're gonna be legend... wait for it... ary!",
            f"✅ By the beard of Zeus! {topic} goal is now {goal} per day! That's what I call staying classy!",
            f"✅ Sweet Lincoln's mullet! {goal} {topic} sessions daily! You're kind of a big deal!",
            f"✅ Holy schnikes! {topic} goal locked in at {goal}! 60% of the time, this works every time!"
        ]
        response = random.choice(burgundy_responses)
        await update.message.reply_text(response)

    async def cmd_quote(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Send a random Ron Burgundy quote"""
        quotes = self.config.get("quotes", {}).get("messages", [])
        if not quotes:
            await update.message.reply_text("Great Caesar's ghost! No quotes available!")
            return

        quote = random.choice(quotes)
        await update.message.reply_text(f"💬 **Ron's Wisdom:**\\n\\n\"{quote}\"\\n\\n_- Ron Burgundy_", parse_mode='Markdown')

    async def cmd_quotes(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Enable or disable random quotes"""
        if len(context.args) != 1 or context.args[0].lower() not in ['on', 'off']:
            current_status = "enabled" if self.config.get("quotes", {}).get("active", True) else "disabled"
            await update.message.reply_text(f"Random quotes are currently **{current_status}**.\\n\\nUsage: /quotes on or /quotes off", parse_mode='Markdown')
            return

        enable = context.args[0].lower() == 'on'

        if "quotes" not in self.config:
            self.config["quotes"] = {"active": True, "messages": []}

        self.config["quotes"]["active"] = enable
        self.save_config()

        status = "enabled" if enable else "disabled"
        if enable:
            response = f"✅ Sweet Lincoln's mullet! Random quotes are now **{status}**! Prepare for wisdom!"
        else:
            response = f"⏸️ Holy schnikes! Random quotes are now **{status}**. The wisdom stops here!"

        await update.message.reply_text(response, parse_mode='Markdown')

    def is_within_reminder_window(self) -> bool:
        """Check if current time is within the reminder window"""
        now = datetime.now().time()
        start_time = time.fromisoformat(self.config["reminder_window_start"])
        end_time = time.fromisoformat(self.config["reminder_window_end"])

        return start_time <= now <= end_time

    def should_send_reminder(self) -> bool:
        """Determine if we should send a reminder now"""
        now = datetime.now()
        today = now.date().isoformat()

        # Reset daily count if it's a new day
        if self.config.get("last_reminder_date") != today:
            self.config["daily_reminder_count"] = 0
            self.config["last_reminder_date"] = today
            self.config["last_reminder_times"] = {}
            self.save_config()

        # Check if we've hit the daily limit
        if self.config["daily_reminder_count"] >= self.config["max_daily_reminders"]:
            return False

        # Check if we're within the reminder window
        if not self.is_within_reminder_window():
            return False

        # Check minimum time between reminders (2 hours)
        last_times = self.config["last_reminder_times"]
        if last_times:
            last_reminder = max(datetime.fromisoformat(t) for t in last_times.values())
            if (now - last_reminder).total_seconds() < 7200:  # 2 hours
                return False

        # Random chance to send reminder (creates unpredictability)
        return random.random() < 0.2  # 20% chance each check

    def should_send_quote(self) -> bool:
        """Determine if we should send a random quote now"""
        quotes_config = self.config.get("quotes", {})
        if not quotes_config.get("active", True):
            return False

        now = datetime.now()
        last_quote_time = quotes_config.get("last_quote_time")
        frequency_hours = quotes_config.get("quote_frequency_hours", 4)

        # Check if we're within the reminder window
        if not self.is_within_reminder_window():
            return False

        # Check if enough time has passed since last quote
        if last_quote_time:
            last_quote = datetime.fromisoformat(last_quote_time)
            if (now - last_quote).total_seconds() < frequency_hours * 3600:
                return False

        # Random chance to send quote (less frequent than reminders)
        return random.random() < 0.05  # 5% chance each check

    async def send_random_quote(self):
        """Send a random Ron Burgundy quote"""
        quotes = self.config.get("quotes", {}).get("messages", [])
        if not quotes:
            return

        try:
            quote = random.choice(quotes)
            message = f"💬 **Ron's Random Wisdom:**\\n\\n\"{quote}\"\\n\\n_- Ron Burgundy_"
            await self.bot.send_message(chat_id=self.chat_id, text=message, parse_mode='Markdown')

            # Update last quote time
            self.config["quotes"]["last_quote_time"] = datetime.now().isoformat()
            self.save_config()

            logger.info(f"Sent random quote: {quote}")

        except Exception as e:
            logger.error(f"Failed to send quote: {e}")

    def should_send_check_in(self) -> tuple[bool, int]:
        """Determine if we should send a check-in and which one (0-3)"""
        now = datetime.now()
        today = now.date().isoformat()
        current_time = now.time()

        check_in_config = self.config.get("check_ins", {})
        check_in_times = check_in_config.get("times", ["09:00", "12:30", "17:30", "21:30"])
        last_check_in_date = check_in_config.get("last_check_in_date")
        completed_today = check_in_config.get("completed_today", [])

        # Reset for new day
        if last_check_in_date != today:
            self.config["check_ins"]["completed_today"] = []
            self.config["check_ins"]["last_check_in_date"] = today
            completed_today = []
            self.save_config()

        # Check each time slot
        for i, check_time_str in enumerate(check_in_times):
            if i in completed_today:
                continue  # Already sent this check-in today

            check_time = time.fromisoformat(check_time_str)
            # Allow 30-minute window after scheduled time
            end_window = datetime.combine(now.date(), check_time) + timedelta(minutes=30)

            if check_time <= current_time <= end_window.time():
                return True, i

        return False, -1

    async def send_check_in(self, check_in_number: int):
        """Send a direct check-in from Ron"""
        today = datetime.now().date().isoformat()
        today_log = self.config.get("activity_log", {}).get(today, {})
        total_completed = sum(today_log.values())

        # Get increasingly spicy if no progress
        if total_completed == 0:
            spice_level = check_in_number  # 0=morning, 1=noon, 2=evening, 3=bedtime

            if spice_level == 0:  # Morning
                messages = [
                    "🌅 **Morning check-in, champ!** Ready to crush some goals today?",
                    "☀️ **Rise and shine, legend!** What's the game plan for today's wellness?",
                    "🏆 **Morning, superstar!** Time to make today count - what are we tackling first?"
                ]
            elif spice_level == 1:  # Noon
                messages = [
                    "🕐 **Noon check-in!** How's the progress looking, sport?",
                    "⏰ **Halfway through the day!** Tell me we've got some wins on the board?",
                    "🎯 **Lunch time reality check!** Any goals getting crushed today?"
                ]
            elif spice_level == 2:  # Evening
                messages = [
                    "🌆 **Evening check!** Holy schnikes, tell me you've done SOMETHING today?",
                    "⚡ **After work check-in!** Great Caesar's ghost, we better have some progress!",
                    "🔥 **End of workday!** By the beard of Zeus, please tell me you didn't waste the whole day!"
                ]
            else:  # Bedtime
                messages = [
                    "🌙 **Bedtime reality check!** Sweet Lincoln's mullet, what the hell happened today?!",
                    "😤 **Final check-in!** Holy shit balls, did you do ANYTHING productive today?",
                    "💀 **Last chance!** Well I'll be a son of a bitch, this day was a complete waste!"
                ]
        else:
            # Positive messages when there's progress
            if check_in_number == 0:  # Morning
                messages = [
                    f"🌅 **Morning check-in!** Great start - {total_completed} activities already! You magnificent bastard!",
                    f"☀️ **Rise and shine!** {total_completed} down already? That's what I call staying classy!"
                ]
            elif check_in_number == 1:  # Noon
                messages = [
                    f"🕐 **Noon update!** {total_completed} activities crushed! Sweet Lincoln's mullet, you're on fire!",
                    f"⏰ **Midday check!** {total_completed} completed! By the beard of Zeus, that's impressive!"
                ]
            elif check_in_number == 2:  # Evening
                messages = [
                    f"🌆 **Evening check!** {total_completed} activities done! Holy schnikes, you're killing it!",
                    f"⚡ **After work update!** {total_completed} completed! That's what I call a productive day!"
                ]
            else:  # Bedtime
                messages = [
                    f"🌙 **Bedtime wrap-up!** {total_completed} activities conquered! You beautiful, beautiful bastard!",
                    f"💤 **Day's end!** {total_completed} goals crushed! Sweet dreams, you legend!"
                ]

        try:
            message = random.choice(messages)
            await self.bot.send_message(chat_id=self.chat_id, text=message, parse_mode='Markdown')

            # Mark this check-in as completed
            self.config["check_ins"]["completed_today"].append(check_in_number)
            self.save_config()

            logger.info(f"Sent check-in #{check_in_number}: {message}")

        except Exception as e:
            logger.error(f"Failed to send check-in: {e}")

    def should_send_reports(self) -> list[str]:
        """Check which reports need to be sent"""
        now = datetime.now()
        today = now.date()
        reports_to_send = []

        reports_config = self.config.get("reports", {})

        # Daily report at 22:00
        if now.hour == 22 and now.minute < 10:  # 10-minute window
            last_daily = reports_config.get("last_daily_report")
            if last_daily != today.isoformat():
                reports_to_send.append("daily")

        # Weekly report on Sunday at 20:00
        if today.weekday() == 6 and now.hour == 20 and now.minute < 10:  # Sunday
            last_weekly = reports_config.get("last_weekly_report")
            if last_weekly != today.isoformat():
                reports_to_send.append("weekly")

        # Monthly report on last day of month at 21:00
        next_day = today + timedelta(days=1)
        if next_day.day == 1 and now.hour == 21 and now.minute < 10:  # Last day of month
            last_monthly = reports_config.get("last_monthly_report")
            if last_monthly != today.isoformat():
                reports_to_send.append("monthly")

        return reports_to_send

    async def send_daily_report(self):
        """Send end of day report with Ron's editorial"""
        today = datetime.now().date().isoformat()
        today_log = self.config.get("activity_log", {}).get(today, {})
        goals = self.config.get("daily_goals", {})

        total_completed = sum(today_log.values())
        total_goals = sum(goals.values())
        percentage = int((total_completed / total_goals * 100)) if total_goals > 0 else 0

        # Ron's editorial based on performance
        if percentage == 100:
            editorial = "🏆 **PERFECT DAY!** Holy shit balls, you crushed every single goal! You magnificent, beautiful bastard - that's what I call staying classy!"
        elif percentage >= 75:
            editorial = "🔥 **DAMN IMPRESSIVE!** By the beard of Zeus, you nearly nailed it! Just a hair away from perfection, you legend!"
        elif percentage >= 50:
            editorial = "⚡ **SOLID EFFORT!** Sweet Lincoln's mullet, you hit the halfway mark! Not bad, not bad at all, sport!"
        elif percentage >= 25:
            editorial = "😤 **UNDERWHELMING!** Great Caesar's ghost, we're barely scraping by here! Tomorrow we step it up, capisce?"
        else:
            editorial = "💀 **WHAT THE HELL?!** Holy schnikes, this was a complete disaster! Did you even try today, you magnificent slacker?!"

        # Detailed breakdown
        breakdown = "\n\n📊 **Daily Breakdown:**\n"
        for topic, goal in goals.items():
            completed = today_log.get(topic, 0)
            if completed >= goal:
                breakdown += f"✅ {topic.title()}: {completed}/{goal}\n"
            elif completed > 0:
                breakdown += f"🔄 {topic.title()}: {completed}/{goal}\n"
            else:
                breakdown += f"❌ {topic.title()}: {completed}/{goal}\n"

        message = f"🌆 **END OF DAY REPORT** • {today}\n\n{editorial}{breakdown}\n\n📈 **Overall: {total_completed}/{total_goals} ({percentage}%)**"

        try:
            await self.bot.send_message(chat_id=self.chat_id, text=message, parse_mode='Markdown')
            self.config["reports"]["last_daily_report"] = today
            self.save_config()
            logger.info("Sent daily report")
        except Exception as e:
            logger.error(f"Failed to send daily report: {e}")

    async def send_weekly_report(self):
        """Send weekly report with Ron's analysis"""
        today = datetime.now().date()
        week_dates = [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]

        weekly_totals = {}
        for topic in self.config["topics"].keys():
            weekly_totals[topic] = sum(
                self.config.get("activity_log", {}).get(date, {}).get(topic, 0)
                for date in week_dates
            )

        total_week_activities = sum(weekly_totals.values())
        total_possible = len(self.config["topics"]) * 7  # 4 topics × 7 days

        # Ron's weekly editorial
        if total_week_activities >= total_possible * 0.85:
            editorial = "🏆 **LEGENDARY WEEK!** Sweet mother of pearl, you absolutely dominated! You're basically a wellness god at this point!"
        elif total_week_activities >= total_possible * 0.65:
            editorial = "🔥 **STRONG WEEK!** By the hammer of Thor, that's some solid consistency! Keep this up and you'll be unstoppable!"
        elif total_week_activities >= total_possible * 0.45:
            editorial = "⚡ **DECENT WEEK!** Not bad, sport! Room for improvement but you're on the right track!"
        else:
            editorial = "💀 **ROUGH WEEK!** Holy shit on a shingle, what happened here?! Next week we're coming back swinging!"

        breakdown = "\n\n📊 **Weekly Breakdown:**\n"
        for topic, total in weekly_totals.items():
            breakdown += f"• {topic.title()}: {total} times\n"

        message = f"📅 **WEEKLY REPORT** • Week of {week_dates[0]}\n\n{editorial}{breakdown}\n\n📈 **Total Activities: {total_week_activities}/{total_possible}**"

        try:
            await self.bot.send_message(chat_id=self.chat_id, text=message, parse_mode='Markdown')
            self.config["reports"]["last_weekly_report"] = today.isoformat()
            self.save_config()
            logger.info("Sent weekly report")
        except Exception as e:
            logger.error(f"Failed to send weekly report: {e}")

    async def send_monthly_report(self):
        """Send monthly report with Ron's big picture analysis"""
        today = datetime.now().date()
        first_of_month = today.replace(day=1)

        # Get all days in the month
        month_dates = []
        current_date = first_of_month
        while current_date <= today:
            month_dates.append(current_date.isoformat())
            current_date += timedelta(days=1)

        monthly_totals = {}
        for topic in self.config["topics"].keys():
            monthly_totals[topic] = sum(
                self.config.get("activity_log", {}).get(date, {}).get(topic, 0)
                for date in month_dates
            )

        total_month_activities = sum(monthly_totals.values())
        days_in_month = len(month_dates)
        total_possible = len(self.config["topics"]) * days_in_month

        # Ron's monthly editorial
        if total_month_activities >= total_possible * 0.80:
            editorial = "🏆 **EPIC MONTH!** Great Odin's raven, you absolutely crushed it! This is the stuff of legends!"
        elif total_month_activities >= total_possible * 0.60:
            editorial = "🔥 **SOLID MONTH!** Sweet Lincoln's mullet, that's some impressive dedication! You're kind of a big deal!"
        elif total_month_activities >= total_possible * 0.40:
            editorial = "⚡ **MIXED BAG!** Some good days, some not so much. But hey, that's life, sport!"
        else:
            editorial = "💀 **WAKE UP CALL!** Holy schnikes, we need to have a serious talk about commitment here!"

        breakdown = "\n\n📊 **Monthly Breakdown:**\n"
        for topic, total in monthly_totals.items():
            avg_per_day = round(total / days_in_month, 1)
            breakdown += f"• {topic.title()}: {total} times ({avg_per_day}/day avg)\n"

        month_name = today.strftime("%B %Y")
        message = f"📅 **MONTHLY REPORT** • {month_name}\n\n{editorial}{breakdown}\n\n📈 **Total Activities: {total_month_activities}/{total_possible}**\n🗓️ **Days tracked: {days_in_month}**"

        try:
            await self.bot.send_message(chat_id=self.chat_id, text=message, parse_mode='Markdown')
            self.config["reports"]["last_monthly_report"] = today.isoformat()
            self.save_config()
            logger.info("Sent monthly report")
        except Exception as e:
            logger.error(f"Failed to send monthly report: {e}")

    async def send_random_reminder(self):
        """Send a random reminder from active topics"""
        active_topics = {
            topic: data for topic, data in self.config["topics"].items()
            if data["active"] and data["messages"]
        }

        if not active_topics:
            return

        # Choose random topic and message
        topic = random.choice(list(active_topics.keys()))
        message = random.choice(active_topics[topic]["messages"])

        try:
            await self.bot.send_message(chat_id=self.chat_id, text=message)

            # Update tracking
            now = datetime.now().isoformat()
            self.config["last_reminder_times"][topic] = now
            self.config["daily_reminder_count"] += 1
            self.save_config()

            logger.info(f"Sent reminder from {topic}: {message}")

        except Exception as e:
            logger.error(f"Failed to send reminder: {e}")

    async def reminder_loop(self):
        """Main loop that checks for reminders, quotes, check-ins, and reports"""
        while self.running:
            try:
                # Priority 1: Check-ins (time-sensitive)
                should_check_in, check_in_number = self.should_send_check_in()
                if should_check_in:
                    await self.send_check_in(check_in_number)

                # Priority 2: Reports (time-sensitive)
                reports_needed = self.should_send_reports()
                for report_type in reports_needed:
                    if report_type == "daily":
                        await self.send_daily_report()
                    elif report_type == "weekly":
                        await self.send_weekly_report()
                    elif report_type == "monthly":
                        await self.send_monthly_report()

                # Priority 3: Regular reminders
                if not should_check_in and not reports_needed:
                    if self.should_send_reminder():
                        await self.send_random_reminder()
                    # Then check for quotes (separate probability)
                    elif self.should_send_quote():
                        await self.send_random_quote()

                # Wait 10 minutes before next check
                await asyncio.sleep(600)

            except Exception as e:
                logger.error(f"Error in reminder loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info("Received shutdown signal")
        self.running = False

    async def run(self):
        """Start the bot and reminder loop"""
        # Set up signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

        logger.info("Starting Telegram Reminder Bot...")

        # Create application
        app = Application.builder().token(self.token).build()

        # Set up command handlers
        app.add_handler(CommandHandler("add", self.cmd_add))
        app.add_handler(CommandHandler("new", self.cmd_new))
        app.add_handler(CommandHandler("list", self.cmd_list))
        app.add_handler(CommandHandler("pause", self.cmd_pause))
        app.add_handler(CommandHandler("resume", self.cmd_resume))
        app.add_handler(CommandHandler("status", self.cmd_status))
        app.add_handler(CommandHandler("test", self.cmd_test))
        app.add_handler(CommandHandler("help", self.cmd_help))

        # Activity tracking handlers
        app.add_handler(CommandHandler("done", self.cmd_done))
        app.add_handler(CommandHandler("progress", self.cmd_progress))
        app.add_handler(CommandHandler("stats", self.cmd_stats))
        app.add_handler(CommandHandler("goals", self.cmd_goals))

        # Quote handlers
        app.add_handler(CommandHandler("quote", self.cmd_quote))
        app.add_handler(CommandHandler("quotes", self.cmd_quotes))

        # Initialize and start the application
        await app.initialize()
        await app.start()

        # Start polling and reminder loop concurrently
        try:
            # Run polling and reminder loop together
            await asyncio.gather(
                app.updater.start_polling(),
                self.reminder_loop()
            )
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            # Cleanup
            app.updater.stop()
            await app.stop()
            await app.shutdown()
            logger.info("Bot stopped")

def main():
    """Main entry point"""
    # Try environment variables first (for cloud deployment)
    telegram_token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("CHAT_ID")

    # Fallback to local config file
    if not telegram_token or not chat_id:
        config_path = Path("bot_config.json")

        if not config_path.exists():
            print("Error: bot_config.json not found and no environment variables set!")
            print("Please create bot_config.json with your Telegram bot token and chat ID:")
            print("""
{
  "telegram_token": "YOUR_BOT_TOKEN_HERE",
  "chat_id": "YOUR_CHAT_ID_HERE"
}
""")
            sys.exit(1)

        with open(config_path) as f:
            bot_config = json.load(f)

        telegram_token = bot_config.get("telegram_token")
        chat_id = bot_config.get("chat_id")

    if not telegram_token or not chat_id:
        print("Error: telegram_token and chat_id must be set in bot_config.json or environment variables")
        sys.exit(1)

    # Create and run bot
    bot = ReminderBot(
        token=telegram_token,
        chat_id=chat_id
    )

    try:
        asyncio.run(bot.run())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")

if __name__ == "__main__":
    main()