import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

def main():
    from imeti.gui.app import ImateApp

    print("Imeti — Image Privacy Tool")
    print("Starting application...")

    app = ImateApp()
    app.mainloop()

if __name__ == "__main__":
    main()
