import os
import subprocess
import sys
import asyncio
import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Bot Token ကို ဒီမှာထည့်ပါ
BOT_TOKEN = "8510060862:AAG6vmFf01uKPvTeRVw2SEw8qbhhpYkvpNQ"

# User များကို ခွင့်ပြုရန် (စိတ်ကြိုက်ပြင်နိုင်)
ALLOWED_USERS = [8014159391]  # လစ်လပ်ထားရင် အကုန်ခွင့်ပြု

# လက်ရှိ run နေတဲ့ processes တွေကို သိမ်းမယ်
active_processes = {}

async def install_requirements(file_path):
    """Python ဖိုင်ထဲက import တွေကိုဖတ်ပြီး လိုအပ်တဲ့ package တွေကို install လုပ်မယ်"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # import နဲ့ from ... import ဆိုတဲ့ စာကြောင်းတွေကိုရှာမယ်
        imports = re.findall(r'^import\s+(\w+)|^from\s+(\w+)\s+import', content, re.MULTILINE)
        
        # standard library မဟုတ်တဲ့ package တွေကို စစ်မယ်
        std_libs = {'sys', 'os', 're', 'math', 'random', 'datetime', 'time', 'json', 
                   'csv', 'sqlite3', 'pathlib', 'glob', 'shutil', 'subprocess', 
                   'threading', 'asyncio', 'collections', 'itertools', 'functools'}
        
        packages_to_install = set()
        for imp in imports:
            for pkg in imp:
                if pkg and pkg not in std_libs:
                    # နာမည်တူတဲ့ package ရှိလား စစ်မယ် (ဥပမာ: PIL -> Pillow)
                    package_map = {
                        'PIL': 'Pillow',
                        'cv2': 'opencv-python',
                        'sklearn': 'scikit-learn',
                        'bs4': 'beautifulsoup4',
                        'yaml': 'pyyaml'
                    }
                    if pkg in package_map:
                        packages_to_install.add(package_map[pkg])
                    else:
                        packages_to_install.add(pkg)
        
        if packages_to_install:
            for package in packages_to_install:
                try:
                    # package ရှိပြီးသားလားစစ်မယ်
                    subprocess.run([sys.executable, '-c', f'import {package}'], 
                                 check=True, capture_output=True)
                except subprocess.CalledProcessError:
                    # မရှိသေးရင် install လုပ်မယ်
                    try:
                        subprocess.run([sys.executable, '-m', 'pip', 'install', package], 
                                     check=True, capture_output=True, text=True)
                        print(f"✅ Installed: {package}")
                    except subprocess.CalledProcessError as e:
                        print(f"❌ Failed to install {package}: {e}")
                        return False, f"{package} install လုပ်ရာမှာ အဆင်မပြေပါ"
        
        return True, "All packages installed successfully"
    
    except Exception as e:
        return False, str(e)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    user_id = update.effective_user.id
    
    if ALLOWED_USERS and user_id not in ALLOWED_USERS:
        await update.message.reply_text("⛔ ခင်ဗျားကို ခွင့်မပြုပါ။")
        return
    
    welcome_text = """
🤖 **Python Hosting Bot မှကြိုဆိုပါတယ်**

ဒီ bot က Python ဖိုင်တွေကို run ပေးနိုင်ပြီး လိုအပ်တဲ့ pip package တွေကို အလိုအလျောက် install လုပ်ပေးပါတယ်။

**အသုံးပြုနည်း:**
• Python ဖိုင်တစ်ခုကို Send လုပ်ပါ
• /run [filename] - ဖိုင်ကို run မယ်
• /stop [filename] - run နေတဲ့ဖိုင်ကို ရပ်မယ်
• /list - ရနိုင်တဲ့ဖိုင်တွေကို ကြည့်မယ်
• /status - run နေတဲ့ processes တွေကို ကြည့်မယ်
    """
    
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle uploaded files"""
    user_id = update.effective_user.id
    
    if ALLOWED_USERS and user_id not in ALLOWED_USERS:
        await update.message.reply_text("⛔ ခင်ဗျားကို ခွင့်မပြုပါ။")
        return
    
    document = update.message.document
    
    # Python ဖိုင်လားစစ်ဆေး
    if not document.file_name.endswith('.py'):
        await update.message.reply_text("❌ Python ဖိုင် (.py) ပဲ တင်လို့ရပါတယ်။")
        return
    
    # ဖိုင်ကို Download လုပ်မယ်
    file = await context.bot.get_file(document.file_id)
    file_path = f"/home/{os.environ.get('USER', 'yourusername')}/uploads/{document.file_name}"
    
    # uploads folder မရှိရင် ဖန်တီးမယ်
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    await file.download_to_drive(file_path)
    
    # ဖိုင်ထဲက import တွေကိုဖတ်ပြီး လိုအပ်တဲ့ package တွေကို အလိုအလျောက် install လုပ်မယ်
    await update.message.reply_text(f"📦 '{document.file_name}' ကို စစ်ဆေးနေပါတယ်...")
    
    success, message = await install_requirements(file_path)
    
    if success:
        await update.message.reply_text(f"✅ ဖိုင် '{document.file_name}' ကို အောင်မြင်စွာ တင်ပြီးပါပြီ။\n/run {document.file_name} နဲ့ run လို့ရပါတယ်။")
    else:
        await update.message.reply_text(f"⚠️ ဖိုင်တင်ပြီးပါပြီ၊ ဒါပေမယ့် package တချို့ install မရပါ။\nError: {message}\n/run {document.file_name} နဲ့ စမ်း run ကြည့်ပါ။")

async def run_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Run a Python file"""
    user_id = update.effective_user.id
    
    if ALLOWED_USERS and user_id not in ALLOWED_USERS:
        await update.message.reply_text("⛔ ခင်ဗျားကို ခွင့်မပြုပါ။")
        return
    
    if not context.args:
        await update.message.reply_text("❌ ဖိုင်နာမည်ထည့်ပေးပါ။\nဥပမာ: /run app.py")
        return
    
    filename = context.args[0]
    file_path = f"/home/{os.environ.get('USER', 'yourusername')}/uploads/{filename}"
    
    if not os.path.exists(file_path):
        await update.message.reply_text(f"❌ '{filename}' ဖိုင် မတွေ့ပါ။")
        return
    
    if filename in active_processes:
        await update.message.reply_text(f"⚠️ '{filename}' က အခု run နေပြီးသားပါ။")
        return
    
    # Run ခါနီးမှာ လိုအပ်တဲ့ package တွေကို ထပ်စစ်မယ်
    await update.message.reply_text(f"🔍 '{filename}' အတွက် လိုအပ်တဲ့ package တွေကို စစ်ဆေးနေပါတယ်...")
    success, message = await install_requirements(file_path)
    
    if not success:
        await update.message.reply_text(f"⚠️ Package install လုပ်ရာမှာ အဆင်မပြေပါ။ ဆက်လက် run မှာလား?\nError: {message}")
        # ဆက်လက် run ချင်ရင် ဒီမှာ confirm ထပ်မေးလို့ရတယ်
        # ဒီဥပမာမှာတော့ ဆက်ပဲ run ပါမယ်
    
    try:
        # Process ကို run မယ်
        process = await asyncio.create_subprocess_exec(
            sys.executable, file_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        active_processes[filename] = process
        
        await update.message.reply_text(f"🚀 '{filename}' ကို စတင် run နေပါပြီ။")
        
        # Process ကို monitor လုပ်မယ်
        asyncio.create_task(monitor_process(update, context, filename, process))
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def monitor_process(update: Update, context: ContextTypes.DEFAULT_TYPE, filename: str, process):
    """Monitor process output"""
    try:
        stdout, stderr = await process.communicate()
        
        if filename in active_processes:
            del active_processes[filename]
        
        output_text = ""
        if stdout:
            output_text += f"**Output:**\n```\n{stdout.decode()}\n```\n"
        if stderr:
            output_text += f"**Error:**\n```\n{stderr.decode()}\n```\n"
        
        if output_text:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"📝 **'{filename}' finished:**\n\n{output_text}",
                parse_mode='Markdown'
            )
        else:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"✅ '{filename}' finished (no output)"
            )
            
    except Exception as e:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"❌ Error monitoring '{filename}': {str(e)}"
        )

async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Stop a running process"""
    user_id = update.effective_user.id
    
    if ALLOWED_USERS and user_id not in ALLOWED_USERS:
        await update.message.reply_text("⛔ ခင်ဗျားကို ခွင့်မပြုပါ။")
        return
    
    if not context.args:
        await update.message.reply_text("❌ ဖိုင်နာမည်ထည့်ပေးပါ။\nဥပမာ: /stop app.py")
        return
    
    filename = context.args[0]
    
    if filename not in active_processes:
        await update.message.reply_text(f"❌ '{filename}' က run နေတာမတွေ့ပါ။")
        return
    
    try:
        process = active_processes[filename]
        process.terminate()
        await process.wait()
        del active_processes[filename]
        await update.message.reply_text(f"⏹️ '{filename}' ကို ရပ်လိုက်ပါပြီ။")
    except Exception as e:
        await update.message.reply_text(f"❌ Error stopping '{filename}': {str(e)}")

async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List available Python files"""
    user_id = update.effective_user.id
    
    if ALLOWED_USERS and user_id not in ALLOWED_USERS:
        await update.message.reply_text("⛔ ခင်ဗျားကို ခွင့်မပြုပါ။")
        return
    
    uploads_dir = f"/home/{os.environ.get('USER', 'yourusername')}/uploads"
    
    if not os.path.exists(uploads_dir):
        await update.message.reply_text("📂 ဖိုင်တွဲ မရှိသေးပါ။")
        return
    
    files = [f for f in os.listdir(uploads_dir) if f.endswith('.py')]
    
    if not files:
        await update.message.reply_text("📂 Python ဖိုင် တစ်ခုမှ မရှိသေးပါ။")
        return
    
    file_list = "\n".join([f"• {f}" + (" (running)" if f in active_processes else "") for f in files])
    
    await update.message.reply_text(f"📁 **ရနိုင်တဲ့ Python ဖိုင်များ:**\n\n{file_list}", parse_mode='Markdown')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show running processes status"""
    user_id = update.effective_user.id
    
    if ALLOWED_USERS and user_id not in ALLOWED_USERS:
        await update.message.reply_text("⛔ ခင်ဗျားကို ခွင့်မပြုပါ။")
        return
    
    if not active_processes:
        await update.message.reply_text("⏸️ လက်ရှိ run နေတဲ့ process မရှိပါ။")
        return
    
    status_text = "**🟢 လက်ရှိ run နေတဲ့ processes:**\n\n"
    for filename in active_processes:
        status_text += f"• {filename}\n"
    
    await update.message.reply_text(status_text, parse_mode='Markdown')

def main():
    """Main function to run the bot"""
    # pip ကို update လုပ်မယ်
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip'], 
                      check=True, capture_output=True)
    except:
        pass
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("run", run_command))
    application.add_handler(CommandHandler("stop", stop_command))
    application.add_handler(CommandHandler("list", list_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(MessageHandler(filters.Document.ALL, handle_file))
    
    print("🤖 Bot စတင်နေပါပြီ...")
    print("📦 Python package တွေကို အလိုအလျောက် install လုပ်ပေးပါမယ်")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()