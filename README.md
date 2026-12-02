A playable 2D chess game and custom move-generation engine built from scratch in Python and Pygame with zero external chess libraries. Everything runs on custom board state management, turn tracking, and piece move logic—checkmate  works now, along with a few other advanced chess rules like en passat AI nearly finished menu hasn't been added.
Prerequisites

    Python 3.x installed on your computer

    Pygame installed via command prompt

Open cmd and install Pygame:
Bash

pip install pygame

Install Instructions

    Download chess.zip containing the project files and piece images:

HTML

<img width="1917" height="1078" alt="image" src="https://github.com/user-attachments/assets/2dfe5fe1-1d2a-4d35-8295-4a1d8f652b33" />

    Extract chess.zip so all scripts and the images folder stay together in the same directory:

HTML

<img width="1917" height="1078" alt="image" src="https://github.com/user-attachments/assets/bd3fc7ab-007c-4913-a9a6-3f5beb649362" />

    Open the chess folder and verify ChessMain.py, ChessEngine.py,ChessMain.exe and images/ are present:

HTML


    Double-click ChessMain.exe (or run python ChessMain.py from the folder in cmd) to launch the board:

HTML

<img width="938" height="1077" alt="image" src="https://github.com/user-attachments/assets/d364e49e-cb40-42e4-a97b-09884c28b9c0" />


Controls

    Click to move a piece: Select a friendly piece on your turn, then click a destination square to move it (click another friendly piece to switch selection or the same square to deselect):

HTML

<img width="652" height="681" alt="image" src="https://github.com/user-attachments/assets/c8da41f8-d87a-4fd1-8567-6a84757851f5" />

    Press Z to undo a move: Step back through previous moves in the game history.
