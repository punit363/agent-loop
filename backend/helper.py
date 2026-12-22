def ask_yes_no(prompt: str) -> bool:
    while True:
        choice = input(f"{prompt} [y/n]: ").strip().lower()
        if choice in ("y", "yes", "YES"):
            return True
        if choice in ("n", "no", "NO"):
            return False
        print("Invalid input. Please enter 'yes' or 'no'.")