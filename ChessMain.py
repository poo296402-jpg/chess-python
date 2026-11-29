import pygame
import ChessEngine
import SmartMoveFinder

pygame.init()
if not pygame.font.get_init():
    pygame.font.init()

DIMENSION = 8
HEIGHT = WIDTH = 800
SQ_SIZE = HEIGHT // DIMENSION
MAX_FPS = 60
IMAGES = {}
COLORS = [pygame.Color("#EEEED2"), pygame.Color("#769656")]


try:
    END_FONT = pygame.font.Font("Cinzel.ttf", 64)
    SUB_FONT = pygame.font.Font("Cinzel.ttf", 22)
except (FileNotFoundError, OSError):
    END_FONT = pygame.font.SysFont("georgia", 64, bold=True)
    SUB_FONT = pygame.font.SysFont("georgia", 22)


def loadImages():
    pieces = ["wp", "wR", "wN", "wB", "wK", "wQ", "bp", "bR", "bN", "bB", "bK", "bQ"]
    for piece in pieces:
        path = f"images/{piece}.png"
        try:
            IMAGES[piece] = pygame.transform.smoothscale(
                pygame.image.load(path), (SQ_SIZE, SQ_SIZE)
            )
        except pygame.error as exc:
            raise RuntimeError(f"Failed to load image '{path}': {exc}") from exc


def in_bounds(row, col):
    return 0 <= row < DIMENSION and 0 <= col < DIMENSION


def is_friendly_piece(gs, row, col):
    if not in_bounds(row, col):
        return False
    piece = gs.board[row][col]
    if not piece or piece == "--" or piece not in IMAGES:
        return False
    return (piece[0] == "w" and gs.whiteToMove) or (piece[0] == "b" and not gs.whiteToMove)


def is_game_over(gs):
    return bool(getattr(gs, "checkMate", False) or getattr(gs, "staleMate", False))


def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Chess")
    clock = pygame.time.Clock()
    loadImages()

    gs = ChessEngine.GameState()
    validMoves = gs.getValidMoves() or []
    gameOver = is_game_over(gs)

    moveMade = False
    shouldAnimate = False
    running = True
    sqSelected = ()
    playerClicks = []
    playerOne = True
    playerTwo = False

    while running:
        humanTurn = (gs.whiteToMove and playerOne) or (not gs.whiteToMove and playerTwo)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False

            elif e.type == pygame.MOUSEBUTTONDOWN:
                if not gameOver and e.button == 1 and humanTurn:
                    location = pygame.mouse.get_pos()
                    col = location[0] // SQ_SIZE
                    row = location[1] // SQ_SIZE
                    if not in_bounds(row, col):
                        continue
                    clicked_sq = (row, col)

                    if sqSelected == clicked_sq:
                        sqSelected = ()
                        playerClicks = []

                    elif sqSelected != ():
                        candidate_move = ChessEngine.Move(sqSelected, clicked_sq, gs.board)
                        if candidate_move in validMoves:
                            playerClicks.append(clicked_sq)
                        elif is_friendly_piece(gs, row, col):
                            sqSelected = clicked_sq
                            playerClicks = [clicked_sq]
                        else:
                            sqSelected = ()
                            playerClicks = []

                    else:
                        if is_friendly_piece(gs, row, col):
                            sqSelected = clicked_sq
                            playerClicks = [clicked_sq]

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_z:
                    if getattr(gs, "moveLog", None):
                        gs.undoMove()
                        if (playerOne and not playerTwo) or (playerTwo and not playerOne):
                            if getattr(gs, "moveLog", None):
                                gs.undoMove()
                        sqSelected = ()
                        playerClicks = []
                        moveMade = True
                        shouldAnimate = False
                elif e.key == pygame.K_r:
                    gs = ChessEngine.GameState()
                    validMoves = gs.getValidMoves() or []
                    gameOver = is_game_over(gs)
                    sqSelected = ()
                    playerClicks = []
                    moveMade = False
                    shouldAnimate = False

        if not gameOver and len(playerClicks) == 2:
            move = ChessEngine.Move(playerClicks[0], playerClicks[1], gs.board)
            for valid_move in validMoves:
                if move == valid_move:
                    print(valid_move.getChessNotation())
                    gs.makeMove(valid_move)
                    moveMade = True
                    shouldAnimate = True
                    break
            sqSelected = ()
            playerClicks = []

        if not gameOver and not humanTurn:
            AIMove = SmartMoveFinder.findBestMove(gs, validMoves)
            if AIMove is None:
                AIMove = SmartMoveFinder.findRandomMove(validMoves)
            if AIMove is not None:
                gs.makeMove(AIMove)
                moveMade = True
                shouldAnimate = True

        if moveMade:
            if shouldAnimate and getattr(gs, "moveLog", None):
                animateMove(gs.moveLog[-1], screen, gs.board, clock)
            validMoves = gs.getValidMoves() or []
            gameOver = is_game_over(gs)
            moveMade = False
            shouldAnimate = False

        drawGameState(screen, gs, validMoves, sqSelected, gameOver)
        clock.tick(MAX_FPS)
        pygame.display.flip()

    pygame.quit()


def highlightSquares(screen, gs, validMoves, sqSelected):
    if sqSelected == ():
        return

    r, c = sqSelected
    if not is_friendly_piece(gs, r, c):
        return

    s = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
    s.fill(pygame.Color(245, 246, 130, 145))
    screen.blit(s, (c * SQ_SIZE, r * SQ_SIZE))

    dot_color = pygame.Color(20, 85, 30, 115)
    ring_width = max(4, SQ_SIZE // 11)
    dot_radius = max(6, SQ_SIZE // 6)
    ring_radius = SQ_SIZE // 2 - ring_width // 2

    for move in validMoves:
        if move.startRow == r and move.startCol == c and in_bounds(move.endRow, move.endCol):
            overlay = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            center = (SQ_SIZE // 2, SQ_SIZE // 2)
            target = gs.board[move.endRow][move.endCol]
            if target != "--" or getattr(move, "isEnpassantMove", False):
                pygame.draw.circle(overlay, dot_color, center, ring_radius, ring_width)
            else:
                pygame.draw.circle(overlay, dot_color, center, dot_radius)
            screen.blit(overlay, (move.endCol * SQ_SIZE, move.endRow * SQ_SIZE))


def drawGameState(screen, gs, validMoves, sqSelected, gameOver):
    drawBoard(screen)
    highlightSquares(screen, gs, validMoves, sqSelected)
    drawPieces(screen, gs.board)
    if gameOver:
        message = "Stalemate!" if getattr(gs, "staleMate", False) else "Checkmate!"

        overlay = pygame.Surface((WIDTH, 120), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        screen.blit(overlay, (0, HEIGHT // 2 - 60))

        text_surface = END_FONT.render(message, True, pygame.Color("white"))
        text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 14))
        screen.blit(text_surface, text_rect)

        sub_surface = SUB_FONT.render("Press R to restart", True, pygame.Color("lightgray"))
        sub_rect = sub_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 32))
        screen.blit(sub_surface, sub_rect)


def drawBoard(screen):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            color = COLORS[(r + c) % 2]
            pygame.draw.rect(screen, color, pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))


def drawPieces(screen, board):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            piece = board[r][c]
            if piece != "--" and piece in IMAGES:
                screen.blit(IMAGES[piece], pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))


def animateMove(move, screen, board, clock):
    if move.pieceMoved not in IMAGES:
        return
    dR = move.endRow - move.startRow
    dC = move.endCol - move.startCol
    distance = max(abs(dR), abs(dC))
    frameCount = min(18, max(10, distance * 4 + 6))

    if frameCount <= 0:
        return

    for frame in range(frameCount + 1):
        t = frame / frameCount
        ease = 1 - (1 - t) ** 3
        r = move.startRow + dR * ease
        c = move.startCol + dC * ease

        drawBoard(screen)
        drawPieces(screen, board)

        if in_bounds(move.endRow, move.endCol):
            endSquareColor = COLORS[(move.endRow + move.endCol) % 2]
            endSquare = pygame.Rect(move.endCol * SQ_SIZE, move.endRow * SQ_SIZE, SQ_SIZE, SQ_SIZE)
            pygame.draw.rect(screen, endSquareColor, endSquare)

            if move.pieceCaptured != "--" and move.pieceCaptured in IMAGES:
                screen.blit(IMAGES[move.pieceCaptured], endSquare)

        screen.blit(IMAGES[move.pieceMoved], pygame.Rect(c * SQ_SIZE, r * SQ_SIZE, SQ_SIZE, SQ_SIZE))
        pygame.display.flip()
        clock.tick(MAX_FPS)


if __name__ == "__main__":
    main()