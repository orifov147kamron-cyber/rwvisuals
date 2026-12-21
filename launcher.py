import json
import shutil
import subprocess
import threading
import tkinter as tk
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from tkinter import messagebox, simpledialog

import minecraft_launcher_lib as mll

CLIENT_ID = ""  # ID вашего приложения Microsoft Azure
REDIRECT = "https://login.microsoftonline.com/common/oauth2/nativeclient"
VERSION = "1.21.11"
GAME_DIR = Path.home() / ".rwvisuals"
MOD_JAR = Path(__file__).with_name("rwvisuals.jar")  # собранный мод рядом с лаунчером

account = None


def login():
    global account
    if not CLIENT_ID:
        messagebox.showerror("Вход", "Сначала впишите CLIENT_ID в launcher.py")
        return
    try:
        ms = mll.microsoft_account
        url, state, verifier = ms.get_secure_login_data(CLIENT_ID, REDIRECT)
        webbrowser.open(url)
        answer = simpledialog.askstring(
            "Вход", "Войдите в браузере и вставьте сюда адрес пустой страницы:")
        if not answer:
            return
        code = ms.parse_auth_code_url(answer, state)
        account = ms.complete_login(CLIENT_ID, None, REDIRECT, code, verifier)
        status.set("Вы вошли как " + account["name"])
    except Exception as e:
        messagebox.showerror("Ошибка входа", repr(e))


def install_fabric_api(mods):
    if list(mods.glob("fabric-api*.jar")):
        return
    query = urllib.parse.urlencode({
        "game_versions": json.dumps([VERSION]),
        "loaders": json.dumps(["fabric"]),
    })
    request = urllib.request.Request(
        "https://api.modrinth.com/v2/project/fabric-api/version?" + query,
        headers={"User-Agent": "rwvisuals-launcher"})
    with urllib.request.urlopen(request) as response:
        file = json.load(response)[0]["files"][0]
    urllib.request.urlretrieve(file["url"], mods / file["filename"])


def say(text):
    root.after(0, status.set, text)


def play():
    try:
        mods = GAME_DIR / "mods"
        mods.mkdir(parents=True, exist_ok=True)

        say("Устанавливаю игру и Fabric (первый раз долго)...")
        loader = mll.fabric.get_latest_loader_version()
        mll.fabric.install_fabric(VERSION, str(GAME_DIR), loader_version=loader)

        say("Ставлю моды...")
        install_fabric_api(mods)
        if MOD_JAR.exists():
            shutil.copy(MOD_JAR, mods / MOD_JAR.name)

        options = {
            "username": account["name"],
            "uuid": account["id"],
            "token": account["access_token"],
            "jvmArguments": ["-Xmx4G"],
        }
        command = mll.command.get_minecraft_command(
            f"fabric-loader-{loader}-{VERSION}", str(GAME_DIR), options)

        say("Игра запущена")
        subprocess.run(command, cwd=GAME_DIR)
        say("Игра закрыта")
    except Exception as e:
        say("Ошибка: " + repr(e))
    finally:
        root.after(0, lambda: play_button.config(state="normal"))


def on_play():
    if account is None:
        messagebox.showinfo("Вход", "Сначала войдите в аккаунт")
        return
    play_button.config(state="disabled")
    threading.Thread(target=play, daemon=True).start()


root = tk.Tk()
root.title("RW Visuals Launcher")
root.geometry("420x260")
root.configure(bg="#14101c")
status = tk.StringVar(value="Не выполнен вход")

tk.Label(root, text="RW Visuals", font=("Segoe UI", 24, "bold"),
         fg="#b066ff", bg="#14101c").pack(pady=18)
tk.Button(root, text="Войти через Microsoft", width=24, command=login).pack(pady=4)
play_button = tk.Button(root, text="Играть", width=24, bg="#b066ff",
                        fg="white", command=on_play)
play_button.pack(pady=4)
tk.Label(root, textvariable=status, fg="white", bg="#14101c",
         wraplength=390).pack(pady=14)
root.mainloop()
