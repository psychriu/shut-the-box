import tkinter as tk
from tkinter import messagebox
import random
from itertools import combinations


# =========================
# MENU HELPERS
# =========================
def clear_root(root):
    for widget in root.winfo_children():
        widget.destroy()


def center_window(window, parent):
    """Center a popup relative to its parent window."""
    window.update_idletasks()
    parent.update_idletasks()

    width = window.winfo_width()
    height = window.winfo_height()

    parent_x = parent.winfo_rootx()
    parent_y = parent.winfo_rooty()
    parent_width = parent.winfo_width()
    parent_height = parent.winfo_height()

    x = parent_x + (parent_width - width) // 2
    y = parent_y + (parent_height - height) // 2

    window.geometry(f"+{x}+{y}")


def show_title(root):
    clear_root(root)

    frame = tk.Frame(root)
    frame.pack(expand=True)

    tk.Label(
        frame,
        text="SHUT THE BOX",
        font=("Arial", 28, "bold")
    ).pack(pady=20)

    tk.Button(
        frame,
        text="Start Game",
        width=20,
        command=lambda: show_mode(root)
    ).pack(pady=6)

    tk.Button(
        frame,
        text="Exit",
        width=20,
        command=root.quit
    ).pack(pady=6)


def show_mode(root):
    clear_root(root)

    frame = tk.Frame(root)
    frame.pack(expand=True)

    tk.Label(
        frame,
        text="Select Mode",
        font=("Arial", 22)
    ).pack(pady=15)

    tk.Button(
        frame,
        text="Player vs Player",
        width=20,
        command=lambda: start_game(root, False)
    ).pack(pady=6)

    tk.Button(
        frame,
        text="Player vs AI",
        width=20,
        command=lambda: start_game(root, True)
    ).pack(pady=6)

    tk.Button(
        frame,
        text="Back",
        width=20,
        command=lambda: show_title(root)
    ).pack(pady=10)


def start_game(root, vs_ai):
    clear_root(root)
    game = ShutTheBox(root)
    game.start_new_game(vs_ai)


# =========================
# GAME CLASS
# =========================
class ShutTheBox:
    TILE_COUNT = 12

    def __init__(self, root):
        self.root = root
        self.root.title("Shut the Box")

        self.vs_ai = False
        self.active_player = 1
        self.current_roll = None
        self.game_over = False
        self.ai_job = None

        self.rng = random.Random()

        self.p1_open = [True] * self.TILE_COUNT
        self.p2_open = [True] * self.TILE_COUNT

        self.p1_selected = set()
        self.p2_selected = set()

        self.p1_has_rolled = False
        self.p2_has_rolled = False

        self.p1_btns = []
        self.p2_btns = []

        self.build_ui()

    # ---------- UI ----------
    def build_ui(self):
        # Player 1 board
        frame1 = tk.Frame(self.root)
        frame1.pack(pady=5)

        tk.Label(
            frame1,
            text="Player 1",
            font=("Arial", 12, "bold")
        ).pack()

        grid1 = tk.Frame(frame1)
        grid1.pack()

        for i in range(self.TILE_COUNT):
            button = tk.Button(
                grid1,
                text=str(i + 1),
                width=4,
                bg="lightgreen",
                command=lambda index=i: self.toggle_tile(index)
            )
            button.grid(
                row=i // 6,
                column=i % 6,
                padx=2,
                pady=2
            )
            self.p1_btns.append(button)

        # Center controls
        middle = tk.Frame(self.root, pady=8)
        middle.pack()

        self.dice_lbl = tk.Label(
            middle,
            text="Roll: -",
            font=("Arial", 12)
        )
        self.dice_lbl.pack()

        self.status_lbl = tk.Label(
            middle,
            text="",
            font=("Arial", 10)
        )
        self.status_lbl.pack(pady=3)

        controls = tk.Frame(middle)
        controls.pack()

        self.roll_btn = tk.Button(
            controls,
            text="Roll Dice",
            width=12,
            command=self.roll_dice
        )
        self.roll_btn.grid(row=0, column=0, padx=5)

        self.submit_btn = tk.Button(
            controls,
            text="Submit",
            width=12,
            state=tk.DISABLED,
            command=self.submit_move
        )
        self.submit_btn.grid(row=0, column=1, padx=5)

        tk.Button(
            controls,
            text="Reset",
            width=12,
            command=self.confirm_reset
        ).grid(row=0, column=2, padx=5)

        tk.Button(
            controls,
            text="Menu",
            width=12,
            command=lambda: show_title(self.root)
        ).grid(row=0, column=3, padx=5)

        # Player 2 / AI board
        frame2 = tk.Frame(self.root)
        frame2.pack(pady=5)

        self.p2_label = tk.Label(
            frame2,
            text="Player 2",
            font=("Arial", 12, "bold")
        )
        self.p2_label.pack()

        grid2 = tk.Frame(frame2)
        grid2.pack()

        for i in range(self.TILE_COUNT):
            button = tk.Button(
                grid2,
                text=str(i + 1),
                width=4,
                bg="lightsalmon",
                command=lambda index=i: self.toggle_tile(index)
            )
            button.grid(
                row=i // 6,
                column=i % 6,
                padx=2,
                pady=2
            )
            self.p2_btns.append(button)

    # ---------- GAME SETUP ----------
    def start_new_game(self, vs_ai):
        self.vs_ai = vs_ai
        self.active_player = 1
        self.current_roll = None
        self.game_over = False

        self.p1_open = [True] * self.TILE_COUNT
        self.p2_open = [True] * self.TILE_COUNT

        self.p1_selected.clear()
        self.p2_selected.clear()

        self.p1_has_rolled = False
        self.p2_has_rolled = False

        if self.ai_job is not None:
            self.root.after_cancel(self.ai_job)
            self.ai_job = None

        for button in self.p1_btns:
            button.config(state=tk.NORMAL, bg="lightgreen")

        for button in self.p2_btns:
            button.config(
                state=tk.DISABLED if vs_ai else tk.NORMAL,
                bg="lightsalmon"
            )

        self.p2_label.config(text="AI" if vs_ai else "Player 2")
        self.dice_lbl.config(text="Roll: -")
        self.status_lbl.config(text="Player 1 turn. Roll the dice.")

        self.roll_btn.config(state=tk.NORMAL)
        self.submit_btn.config(state=tk.DISABLED)

    # ---------- HELPERS ----------
    def current_open_tiles(self):
        return self.p1_open if self.active_player == 1 else self.p2_open

    def current_selected_tiles(self):
        return self.p1_selected if self.active_player == 1 else self.p2_selected

    def current_buttons(self):
        return self.p1_btns if self.active_player == 1 else self.p2_btns

    def can_make_sum(self, target, open_tiles):
        numbers = [
            index + 1
            for index, is_open in enumerate(open_tiles)
            if is_open
        ]

        for count in range(1, len(numbers) + 1):
            for combo in combinations(numbers, count):
                if sum(combo) == target:
                    return True

        return False

    def find_first_valid_combo(self, target, open_tiles):
        numbers = [
            index + 1
            for index, is_open in enumerate(open_tiles)
            if is_open
        ]

        for count in range(1, len(numbers) + 1):
            for combo in combinations(numbers, count):
                if sum(combo) == target:
                    return combo

        return None

    def set_board_enabled(self, buttons, open_tiles, enabled):
        for index, button in enumerate(buttons):
            if not open_tiles[index]:
                button.config(state=tk.DISABLED)
            elif enabled:
                button.config(state=tk.NORMAL)
            else:
                button.config(state=tk.DISABLED)

    # ---------- PLAYER ACTIONS ----------
    def toggle_tile(self, index):
        if self.game_over:
            return

        # The AI board can never be clicked by the human player.
        if self.vs_ai and self.active_player == 2:
            return

        # Tiles cannot be selected before rolling.
        has_rolled = (
            self.p1_has_rolled
            if self.active_player == 1
            else self.p2_has_rolled
        )
        if not has_rolled:
            return

        open_tiles = self.current_open_tiles()
        selected = self.current_selected_tiles()
        buttons = self.current_buttons()

        if not open_tiles[index]:
            return

        if index in selected:
            selected.remove(index)
            base_color = (
                "lightgreen"
                if self.active_player == 1
                else "lightsalmon"
            )
            buttons[index].config(bg=base_color)
        else:
            selected.add(index)
            buttons[index].config(bg="orange")

        self.submit_btn.config(
            state=tk.NORMAL if selected else tk.DISABLED
        )

    def roll_dice(self):
        if self.game_over:
            return

        if self.vs_ai and self.active_player == 2:
            return

        if self.active_player == 1 and self.p1_has_rolled:
            return

        if self.active_player == 2 and self.p2_has_rolled:
            return

        # A new roll starts a fresh selection for this player's turn.
        selected = self.current_selected_tiles()
        buttons = self.current_buttons()
        base_color = (
            "lightgreen"
            if self.active_player == 1
            else "lightsalmon"
        )

        for index in selected:
            buttons[index].config(bg=base_color)
        selected.clear()

        d1 = self.rng.randint(1, 6)
        d2 = self.rng.randint(1, 6)
        self.current_roll = d1 + d2

        self.dice_lbl.config(
            text=f"Roll: {d1} + {d2} = {self.current_roll}"
        )

        if self.active_player == 1:
            self.p1_has_rolled = True
        else:
            self.p2_has_rolled = True

        self.roll_btn.config(state=tk.DISABLED)
        self.submit_btn.config(state=tk.DISABLED)

        if not self.can_make_sum(self.current_roll, self.current_open_tiles()):
            self.end_game()
            return

        self.status_lbl.config(
            text=f"Player {self.active_player}: select tiles that add up to {self.current_roll}."
        )

    def submit_move(self):
        if self.game_over or self.current_roll is None:
            return

        if self.vs_ai and self.active_player == 2:
            return

        has_rolled = (
            self.p1_has_rolled
            if self.active_player == 1
            else self.p2_has_rolled
        )
        if not has_rolled:
            return

        selected = self.current_selected_tiles()
        if not selected:
            return

        total = sum(index + 1 for index in selected)

        if total != self.current_roll:
            messagebox.showwarning(
                "Invalid Move",
                "The selected tiles must add up to the dice roll."
            )
            return

        open_tiles = self.current_open_tiles()
        buttons = self.current_buttons()

        for index in selected:
            open_tiles[index] = False
            buttons[index].config(
                state=tk.DISABLED,
                bg="lightgray"
            )

        selected.clear()
        self.submit_btn.config(state=tk.DISABLED)

        self.switch_player()

    # ---------- TURN FLOW ----------
    def switch_player(self):
        if self.game_over:
            return

        self.active_player = 2 if self.active_player == 1 else 1

        self.p1_selected.clear()
        self.p2_selected.clear()

        self.submit_btn.config(state=tk.DISABLED)

        if self.active_player == 1:
            self.p1_has_rolled = False
            self.roll_btn.config(state=tk.NORMAL)
            self.status_lbl.config(text="Player 1 turn. Roll the dice.")
        else:
            self.p2_has_rolled = False

            if self.vs_ai:
                self.roll_btn.config(state=tk.DISABLED)
                self.status_lbl.config(text="AI turn...")
                self.ai_job = self.root.after(600, self.ai_move)
            else:
                self.roll_btn.config(state=tk.NORMAL)
                self.status_lbl.config(text="Player 2 turn. Roll the dice.")

    # ---------- AI ----------
    def ai_move(self):
        self.ai_job = None

        if self.game_over or not self.vs_ai or self.active_player != 2:
            return

        d1 = self.rng.randint(1, 6)
        d2 = self.rng.randint(1, 6)
        roll = d1 + d2
        self.current_roll = roll

        self.dice_lbl.config(
            text=f"AI Roll: {d1} + {d2} = {roll}"
        )

        self.p2_has_rolled = True

        if not self.can_make_sum(roll, self.p2_open):
            self.end_game()
            return

        combo = self.find_first_valid_combo(roll, self.p2_open)

        # A valid combination must exist because can_make_sum returned True.
        if combo is None:
            self.end_game()
            return

        for number in combo:
            index = number - 1
            self.p2_open[index] = False
            self.p2_btns[index].config(
                state=tk.DISABLED,
                bg="lightgray"
            )

        self.status_lbl.config(text="AI completed its move.")
        self.switch_player()

    # ---------- GAME OVER ----------
    def end_game(self):
        if self.game_over:
            return

        self.game_over = True
        self.roll_btn.config(state=tk.DISABLED)
        self.submit_btn.config(state=tk.DISABLED)

        for button in self.p1_btns + self.p2_btns:
            button.config(state=tk.DISABLED)

        p1_score = sum(
            index + 1
            for index, is_open in enumerate(self.p1_open)
            if is_open
        )
        p2_score = sum(
            index + 1
            for index, is_open in enumerate(self.p2_open)
            if is_open
        )

        opponent_name = "AI" if self.vs_ai else "Player 2"

        if p1_score < p2_score:
            winner = "Player 1 Wins!"
        elif p2_score < p1_score:
            winner = f"{opponent_name} Wins!"
        else:
            winner = "Tie!"

        self.show_game_over_popup(
            p1_score,
            p2_score,
            winner,
            opponent_name
        )

    def show_game_over_popup(self, p1_score, p2_score, winner, opponent_name):
        popup = tk.Toplevel(self.root)
        popup.title("Game Over")
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(
            popup,
            text="GAME OVER",
            font=("Arial", 14, "bold")
        ).pack(pady=10)

        tk.Label(
            popup,
            text=f"Player 1: {p1_score}\n{opponent_name}: {p2_score}",
            font=("Arial", 11)
        ).pack(pady=5)

        tk.Label(
            popup,
            text=winner,
            font=("Arial", 12, "bold")
        ).pack(pady=10)

        tk.Button(
            popup,
            text="Play Again",
            width=15,
            command=lambda: self.close_popup_and_restart(
                popup, self.vs_ai
            )
        ).pack(pady=5)

        tk.Button(
            popup,
            text="Back to Menu",
            width=15,
            command=lambda: self.close_popup_and_menu(popup)
        ).pack(pady=5)

        center_window(popup, self.root)

    # ---------- RESET ----------
    def confirm_reset(self):
        if self.game_over:
            return

        popup = tk.Toplevel(self.root)
        popup.title("Reset Game")
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(
            popup,
            text="Are you sure you want to reset the game?",
            font=("Arial", 11)
        ).pack(padx=18, pady=15)

        button_frame = tk.Frame(popup)
        button_frame.pack(pady=8)

        tk.Button(
            button_frame,
            text="Yes",
            width=10,
            command=lambda: self.close_popup_and_restart(
                popup, self.vs_ai
            )
        ).grid(row=0, column=0, padx=6)

        tk.Button(
            button_frame,
            text="No",
            width=10,
            command=popup.destroy
        ).grid(row=0, column=1, padx=6)

        center_window(popup, self.root)

    # ---------- POPUP HELPERS ----------
    def close_popup_and_restart(self, popup, vs_ai):
        popup.destroy()
        start_game(self.root, vs_ai)

    def close_popup_and_menu(self, popup):
        popup.destroy()
        show_title(self.root)


# =========================
# START APP
# =========================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Shut the Box")
    root.geometry("820x500")
    show_title(root)
    root.mainloop()
