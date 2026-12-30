import tkinter as tk

from bonsai_app.main_window import BonsaiApp


def main() -> None:
    root = tk.Tk()
    BonsaiApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
