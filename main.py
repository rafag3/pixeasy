# main.py
# Entry point do PixEasy
# Execute: python main.py

import sys
import os

# Garantir que o diretório raiz esteja no path para imports funcionarem
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.app import AppPixEasy


def main():
    """Inicializa e executa o aplicativo PixEasy."""
    app = AppPixEasy()
    app.mainloop()


if __name__ == "__main__":
    main()
