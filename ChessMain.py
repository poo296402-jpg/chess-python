import os
import sys
import pygame
import ChessEngine
import SmartMoveFinder


def resource_path(relative_path):
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


pygame.init()
if not pygame.font.get_init():
    pygame.font.init()

DIMENSION = 8
BOARD_SIZE = 744  # 8 * 93 = exact square size, fits 1080p with top/bottom bars
WIDTH = BOARD_SIZE
TOP_BAR_H = 44
BOTTOM_BAR_H = 44
BOARD_TOP = TOP_BAR_H
HEIGHT = TOP_BAR_H + BOARD_SIZE + BOTTOM_BAR_H
MOVE_LOG_PANEL = 250
MOVE_LOG_HEIGHT = HEIGHT
SQ_SIZE = BOARD_SIZE // DIMENSION
MAX_FPS = 60
IMAGES = {}
MINI_ICONS = {}
COLORS = [pygame.Color("#EEEED2"), pygame.Color("#769656"), pygame.Color("#1E2229")]
FLIPPED_BOARD = False

_LOG_PAD_X = 12
_LOG_PAD_Y = 56
_LOG_LINE_SPACING = 6
_LOG_SCROLLBAR_W = 8
_scrollbar_thumb_rect = None
_scrollbar_track_rect = None
_scrollbar_max_scroll = 0
_board_surface_cache = None
_board_cache_flipped = None
_move_log_surf_cache = {}


def to_view_rc(row, col):
    if FLIPPED_BOARD:
        return (DIMENSION - 1 - row, DIMENSION - 1 - col)
    return (row, col)


def from_view_rc(vrow, vcol):
    if FLIPPED_BOARD:
        return (DIMENSION - 1 - vrow, DIMENSION - 1 - vcol)
    return (vrow, vcol)


def load_font(size, bold=False):
    try:
        return pygame.font.Font(resource_path("Cinzel.ttf"), size)
    except (FileNotFoundError, OSError):
        return pygame.font.SysFont("georgia", size, bold=bold)


END_FONT = load_font(58, bold=True)
SUB_FONT = load_font(18)
HEADER_FONT = load_font(22, bold=True)


def loadImages():
    pieces = ["wp", "wR", "wN", "wB", "wK", "wQ", "bp", "bR", "bN", "bB", "bK", "bQ"]
    for piece in pieces:
        path = resource_path(os.path.join("images", f"{piece}.png"))
        try:
            full_img = pygame.transform.smoothscale(
                pygame.image.load(path), (SQ_SIZE, SQ_SIZE)
            )
            IMAGES[piece] = full_img
            MINI_ICONS[piece] = pygame.transform.smoothscale(full_img, (28, 28))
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


def draw_button(screen, rect, text, font, is_selected=False, is_hovered=False):
    if is_selected:
        bg_color = pygame.Color("#769656")
        border_color = pygame.Color("#EEEED2")
        text_color = pygame.Color("white")
    elif is_hovered:
        bg_color = pygame.Color("#363D49")
        border_color = pygame.Color("#769656")
        text_color = pygame.Color("#EEEED2")
    else:
        bg_color = pygame.Color("#2A2F38")
        border_color = pygame.Color("#4A5260")
        text_color = pygame.Color("lightgray")

    pygame.draw.rect(screen, bg_color, rect, border_radius=8)
    pygame.draw.rect(screen, border_color, rect, width=2, border_radius=8)

    txt_surf = font.render(text, True, text_color)
    txt_rect = txt_surf.get_rect(center=rect.center)
    screen.blit(txt_surf, txt_rect)


def show_menu(screen, clock):
    title_font = load_font(64, bold=True)
    section_font = load_font(20, bold=True)
    btn_font = load_font(17, bold=True)
    play_font = load_font(28, bold=True)

    modes = [
        ("Play as White", True, False),
        ("Play as Black", False, True),
        ("2 Players", True, True),
        ("AI vs AI", False, False),
    ]
    difficulties = [
        ("Easy (Random)", 0),
        ("Medium (Depth 2)", 2),
        ("Hard (Depth 3)", 3),
    ]

    selected_mode = 0
    selected_diff = 1

    total_w = WIDTH + MOVE_LOG_PANEL
    center_x = total_w // 2

    mode_rects = []
    btn_w, btn_h = 230, 46
    gap = 18
    for i in range(len(modes)):
        col = i % 2
        row = i // 2
        x = center_x - btn_w - gap // 2 + col * (btn_w + gap)
        y = 240 + row * (btn_h + gap)
        mode_rects.append(pygame.Rect(x, y, btn_w, btn_h))

    diff_rects = []
    diff_w = 228
    total_diff_w = len(difficulties) * diff_w + (len(difficulties) - 1) * gap
    start_diff_x = center_x - total_diff_w // 2
    for i in range(len(difficulties)):
        x = start_diff_x + i * (diff_w + gap)
        diff_rects.append(pygame.Rect(x, 420, diff_w, btn_h))

    play_rect = pygame.Rect(center_x - 135, 535, 270, 60)

    while True:
        mouse_pos = pygame.mouse.get_pos()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return None
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for i, rect in enumerate(mode_rects):
                    if rect.collidepoint(mouse_pos):
                        selected_mode = i
                for i, rect in enumerate(diff_rects):
                    if rect.collidepoint(mouse_pos):
                        selected_diff = i
                if play_rect.collidepoint(mouse_pos):
                    _, p1, p2 = modes[selected_mode]
                    _, depth = difficulties[selected_diff]
                    return p1, p2, depth

        screen.fill(COLORS[2])

        title_surf = title_font.render("CHESS", True, COLORS[0])
        screen.blit(title_surf, title_surf.get_rect(center=(center_x, 110)))

        mode_lbl = section_font.render("GAME MODE", True, COLORS[1])
        screen.blit(mode_lbl, mode_lbl.get_rect(center=(center_x, 205)))

        diff_lbl = section_font.render("AI DIFFICULTY", True, COLORS[1])
        screen.blit(diff_lbl, diff_lbl.get_rect(center=(center_x, 385)))

        for i, (label, _, _) in enumerate(modes):
            rect = mode_rects[i]
            draw_button(
                screen,
                rect,
                label,
                btn_font,
                selected_mode == i,
                rect.collidepoint(mouse_pos),
            )

        for i, (label, _) in enumerate(difficulties):
            rect = diff_rects[i]
            draw_button(
                screen,
                rect,
                label,
                btn_font,
                selected_diff == i,
                rect.collidepoint(mouse_pos),
            )

        play_hover = play_rect.collidepoint(mouse_pos)
        play_bg = pygame.Color("#88AC62") if play_hover else COLORS[1]
        pygame.draw.rect(screen, play_bg, play_rect, border_radius=12)
        pygame.draw.rect(screen, COLORS[0], play_rect, width=3, border_radius=12)
        play_surf = play_font.render("PLAY", True, pygame.Color("white"))
        screen.blit(play_surf, play_surf.get_rect(center=play_rect.center))

        hint_surf = load_font(15).render(
            "In-Game: Z = Undo  |  R = Restart  |  F = Flip  |  M = Menu",
            True,
            pygame.Color("gray"),
        )
        screen.blit(hint_surf, hint_surf.get_rect(center=(center_x, HEIGHT - 22)))

        clock.tick(MAX_FPS)
        pygame.display.flip()


def get_ai_move(gs, validMoves, aiDepth):
    if not validMoves:
        return None
    if aiDepth == 0:
        return SmartMoveFinder.findRandomMove(validMoves)

    if hasattr(SmartMoveFinder, "findBestMove"):
        try:
            move = SmartMoveFinder.findBestMove(gs, validMoves, aiDepth)
        except TypeError:
            SmartMoveFinder.DEPTH = aiDepth
            move = SmartMoveFinder.findBestMove(gs, validMoves)
    elif hasattr(SmartMoveFinder, "findBestMoveNegaMax"):
        move = SmartMoveFinder.findBestMoveNegaMax(gs, validMoves, aiDepth)
    else:
        SmartMoveFinder.DEPTH = aiDepth
        move = SmartMoveFinder.findBestMoveMinMax(gs, validMoves)

    if move is None:
        move = SmartMoveFinder.findRandomMove(validMoves)
    return move


def _scroll_from_scrollbar_y(pointer_y, grab_offset=0):
    track = _scrollbar_track_rect
    thumb = _scrollbar_thumb_rect
    max_scroll = _scrollbar_max_scroll
    if track is None or thumb is None or max_scroll >= 0:
        return 0
    scrollable_range = max(1, track.height - thumb.height)
    desired_top = pointer_y - grab_offset
    clamped_top = max(track.y, min(track.y + scrollable_range, desired_top))
    ratio = (clamped_top - track.y) / scrollable_range
    return int(round(ratio * max_scroll))


def _get_cached_move_log_surf(move, label, color_key, color_val, font):
    cache_key = (id(move), label, color_key)
    surf = _move_log_surf_cache.get(cache_key)
    if surf is None:
        if len(_move_log_surf_cache) > 512:
            _move_log_surf_cache.clear()
        surf = font.render(label, True, color_val)
        _move_log_surf_cache[cache_key] = surf
    return surf


def find_king_sq(board, white_to_move):
    target = "wK" if white_to_move else "bK"
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            if board[r][c] == target:
                return (r, c)
    return None


def drawSpecialHighlights(screen, gs, sqSelected):
    move_log = getattr(gs, "moveLog", None) or []
    if move_log:
        last = move_log[-1]
        for r, c in ((last.startRow, last.startCol), (last.endRow, last.endCol)):
            if in_bounds(r, c) and (r, c) != sqSelected:
                vr, vc = to_view_rc(r, c)
                s = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                s.fill(pygame.Color(186, 202, 68, 115))
                screen.blit(s, (vc * SQ_SIZE, BOARD_TOP + vr * SQ_SIZE))

    if is_side_in_check(gs):
        k_sq = find_king_sq(gs.board, gs.whiteToMove)
        if k_sq is not None:
            vr, vc = to_view_rc(k_sq[0], k_sq[1])
            s = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            s.fill(pygame.Color(220, 38, 38, 150))
            screen.blit(s, (vc * SQ_SIZE, BOARD_TOP + vr * SQ_SIZE))


def highlightSquares(screen, gs, validMoves, sqSelected):
    if sqSelected == ():
        return

    r, c = sqSelected
    if not is_friendly_piece(gs, r, c):
        return

    vr, vc = to_view_rc(r, c)
    s = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
    s.fill(pygame.Color(245, 246, 130, 145))
    screen.blit(s, (vc * SQ_SIZE, BOARD_TOP + vr * SQ_SIZE))

    dot_color = pygame.Color(20, 85, 30, 115)
    ring_width = max(4, SQ_SIZE // 11)
    dot_radius = max(6, SQ_SIZE // 6)
    ring_radius = SQ_SIZE // 2 - ring_width // 2

    for move in validMoves:
        if move.startRow == r and move.startCol == c and in_bounds(move.endRow, move.endCol):
            evr, evc = to_view_rc(move.endRow, move.endCol)
            overlay = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            center = (SQ_SIZE // 2, SQ_SIZE // 2)
            target = gs.board[move.endRow][move.endCol]
            if target != "--" or getattr(move, "isEnpassantMove", False):
                pygame.draw.circle(overlay, dot_color, center, ring_radius, ring_width)
            else:
                pygame.draw.circle(overlay, dot_color, center, dot_radius)
            screen.blit(overlay, (evc * SQ_SIZE, BOARD_TOP + evr * SQ_SIZE))


def drawGameState(screen, gs, validMoves, sqSelected, gameOver, moveLogFont, moveLogScrollY):
    screen.fill(COLORS[2])
    drawCapturedBars(screen, gs.board)
    drawBoard(screen)
    drawSpecialHighlights(screen, gs, sqSelected)
    highlightSquares(screen, gs, validMoves, sqSelected)
    drawPieces(screen, gs.board)
    moveLogScrollY = drawMoveLog(screen, gs, moveLogFont, moveLogScrollY)
    if gameOver:
        message = "Stalemate!" if getattr(gs, "staleMate", False) else "Checkmate!"
        board_center_y = BOARD_TOP + BOARD_SIZE // 2

        overlay = pygame.Surface((WIDTH, 120), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        screen.blit(overlay, (0, board_center_y - 60))

        text_surface = END_FONT.render(message, True, pygame.Color("white"))
        text_rect = text_surface.get_rect(center=(WIDTH // 2, board_center_y - 14))
        screen.blit(text_surface, text_rect)

        sub_surface = SUB_FONT.render(
            "Press R to restart or M for menu", True, pygame.Color("lightgray")
        )
        sub_rect = sub_surface.get_rect(center=(WIDTH // 2, board_center_y + 28))
        screen.blit(sub_surface, sub_rect)
    return moveLogScrollY


def drawBoard(screen):
    global _board_surface_cache, _board_cache_flipped
    if _board_surface_cache is None or _board_cache_flipped != FLIPPED_BOARD:
        surf = pygame.Surface((BOARD_SIZE, BOARD_SIZE))
        coord_font = load_font(max(13, SQ_SIZE // 6), bold=True)
        pad = max(4, SQ_SIZE // 18)

        for vr in range(DIMENSION):
            for vc in range(DIMENSION):
                r, c = from_view_rc(vr, vc)
                sq_color = COLORS[(r + c) % 2]
                rect = pygame.Rect(vc * SQ_SIZE, vr * SQ_SIZE, SQ_SIZE, SQ_SIZE)
                pygame.draw.rect(surf, sq_color, rect)

                label_color = COLORS[1] if (r + c) % 2 == 0 else COLORS[0]

                if vc == 0:
                    rank_surf = coord_font.render(RANKS[r], True, label_color)
                    surf.blit(rank_surf, (rect.x + pad, rect.y + pad - 1))

                if vr == DIMENSION - 1:
                    file_surf = coord_font.render(FILES[c], True, label_color)
                    surf.blit(
                        file_surf,
                        (
                            rect.right - file_surf.get_width() - pad,
                            rect.bottom - file_surf.get_height() - pad + 2,
                        ),
                    )

        _board_surface_cache = surf
        _board_cache_flipped = FLIPPED_BOARD

    screen.blit(_board_surface_cache, (0, BOARD_TOP))


def drawPieces(screen, board):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            piece = board[r][c]
            if piece != "--" and piece in IMAGES:
                vr, vc = to_view_rc(r, c)
                screen.blit(
                    IMAGES[piece],
                    (vc * SQ_SIZE, BOARD_TOP + vr * SQ_SIZE),
                )


def drawMoveLog(screen, gs, moveLogFont, scrollY):
    global _scrollbar_thumb_rect, _scrollbar_track_rect, _scrollbar_max_scroll

    moveLogRect = pygame.Rect(WIDTH, 0, MOVE_LOG_PANEL, MOVE_LOG_HEIGHT)
    pygame.draw.rect(screen, COLORS[2], moveLogRect)

    headerText = HEADER_FONT.render("Move Log", True, COLORS[0])
    screen.blit(headerText, (WIDTH + 16, 12))
    pygame.draw.line(
        screen, pygame.Color("#3A404C"), (WIDTH + 12, 46), (WIDTH + MOVE_LOG_PANEL - 12, 46), 2
    )

    moveLog = getattr(gs, "moveLog", []) or []
    content_w = MOVE_LOG_PANEL - _LOG_PAD_X * 2 - _LOG_SCROLLBAR_W - 6
    col_width = max(40, content_w // 2)
    row_height = moveLogFont.get_linesize() + _LOG_LINE_SPACING
    view_h = max(1, MOVE_LOG_HEIGHT - _LOG_PAD_Y - 8)

    total_rows = (len(moveLog) + 1) // 2
    content_h = total_rows * row_height
    max_scroll = min(0, view_h - content_h)
    _scrollbar_max_scroll = max_scroll

    if scrollY <= -900000:
        scrollY = max_scroll
    else:
        scrollY = max(max_scroll, min(0, scrollY))

    track_rect = pygame.Rect(
        WIDTH + MOVE_LOG_PANEL - _LOG_SCROLLBAR_W - 4,
        _LOG_PAD_Y,
        _LOG_SCROLLBAR_W,
        view_h,
    )
    _scrollbar_track_rect = track_rect

    clipRect = pygame.Rect(WIDTH, _LOG_PAD_Y, MOVE_LOG_PANEL - _LOG_SCROLLBAR_W - 6, view_h)
    screen.set_clip(clipRect)

    white_col = pygame.Color("white")
    black_col = pygame.Color("#D0D5DD")

    for i in range(0, len(moveLog), 2):
        row_idx = i // 2
        y = moveLogRect.y + _LOG_PAD_Y + row_idx * row_height + scrollY

        if y + row_height < clipRect.top or y > clipRect.bottom:
            continue

        white_move = moveLog[i]
        white_label = f"{row_idx + 1}. {get_move_label(white_move)}"
        white_surface = _get_cached_move_log_surf(
            white_move, white_label, "w", white_col, moveLogFont
        )
        screen.blit(white_surface, (moveLogRect.x + _LOG_PAD_X, y))

        if i + 1 < len(moveLog):
            black_move = moveLog[i + 1]
            black_label = get_move_label(black_move)
            black_surface = _get_cached_move_log_surf(
                black_move, black_label, "b", black_col, moveLogFont
            )
            screen.blit(black_surface, (moveLogRect.x + _LOG_PAD_X + col_width, y))

    screen.set_clip(None)

    if content_h > view_h and max_scroll < 0:
        pygame.draw.rect(screen, pygame.Color("#2A2F38"), track_rect, border_radius=4)
        thumb_h = max(26, min(view_h, int(view_h * (view_h / content_h))))
        scrollable_range = max(1, track_rect.height - thumb_h)
        scroll_ratio = max(0.0, min(1.0, scrollY / max_scroll))
        thumb_y = track_rect.y + int(scroll_ratio * scrollable_range)
        thumb_rect = pygame.Rect(track_rect.x, thumb_y, track_rect.width, thumb_h)
        _scrollbar_thumb_rect = thumb_rect

        mouse_pos = pygame.mouse.get_pos()
        thumb_color = (
            pygame.Color("#88AC62")
            if thumb_rect.inflate(8, 4).collidepoint(mouse_pos)
            else pygame.Color("#769656")
        )
        pygame.draw.rect(screen, thumb_color, thumb_rect, border_radius=4)
    else:
        _scrollbar_thumb_rect = None

    return scrollY


def animateMove(move, screen, board, clock):
    if move.pieceMoved not in IMAGES:
        return
    svr, svc = to_view_rc(move.startRow, move.startCol)
    evr, evc = to_view_rc(move.endRow, move.endCol)
    dR = evr - svr
    dC = evc - svc
    distance = max(abs(dR), abs(dC))
    frameCount = min(14, max(8, distance * 3 + 5))
    if frameCount <= 0:
        return
    for frame in range(frameCount + 1):
        t = frame / frameCount
        ease = 1 - (1 - t) ** 3
        r = svr + dR * ease
        c = svc + dC * ease
        screen.fill(COLORS[2])
        drawCapturedBars(screen, board)
        drawBoard(screen)
        drawPieces(screen, board)
        if in_bounds(move.endRow, move.endCol):
            endSquareColor = COLORS[(move.endRow + move.endCol) % 2]
            endSquare = pygame.Rect(
                evc * SQ_SIZE, BOARD_TOP + evr * SQ_SIZE, SQ_SIZE, SQ_SIZE
            )
            pygame.draw.rect(screen, endSquareColor, endSquare)
            if move.pieceCaptured != "--" and move.pieceCaptured in IMAGES:
                screen.blit(IMAGES[move.pieceCaptured], endSquare)
        screen.blit(
            IMAGES[move.pieceMoved],
            (c * SQ_SIZE, BOARD_TOP + r * SQ_SIZE),
        )
        pygame.display.flip()
        clock.tick(MAX_FPS)


def prompt_pawn_promotion(screen, clock, white_to_move, end_row=0, end_col=0):
    btn_font = load_font(14, bold=True)
    prefix = "w" if white_to_move else "b"

    options = [
        ("Q", f"{prefix}Q"),
        ("R", f"{prefix}R"),
        ("B", f"{prefix}B"),
        ("N", f"{prefix}N"),
    ]

    v_end_row, v_end_col = to_view_rc(end_row, end_col)
    slot_size = 52
    gap = 6
    pad = 8
    vertical = v_end_row not in (0, DIMENSION - 1)
    board_bottom = BOARD_TOP + BOARD_SIZE

    if vertical:
        menu_w = slot_size + pad * 2
        menu_h = len(options) * slot_size + (len(options) - 1) * gap + pad * 2
        menu_x = (v_end_col + 1) * SQ_SIZE + 6
        if menu_x + menu_w > WIDTH - 6:
            menu_x = max(6, v_end_col * SQ_SIZE - menu_w - 6)
        menu_y = max(
            BOARD_TOP + 6, min(board_bottom - menu_h - 6, BOARD_TOP + v_end_row * SQ_SIZE)
        )
    else:
        menu_w = len(options) * slot_size + (len(options) - 1) * gap + pad * 2
        menu_h = slot_size + pad * 2
        menu_x = max(6, min(WIDTH - menu_w - 6, v_end_col * SQ_SIZE - (menu_w - SQ_SIZE) // 2))
        if v_end_row == 0:
            menu_y = min(board_bottom - menu_h - 6, BOARD_TOP + SQ_SIZE + 6)
        else:
            menu_y = max(BOARD_TOP + 6, BOARD_TOP + v_end_row * SQ_SIZE - menu_h - 6)

    panel_rect = pygame.Rect(menu_x, menu_y, menu_w, menu_h)
    btn_rects = []
    for i in range(len(options)):
        if vertical:
            bx = panel_rect.x + pad
            by = panel_rect.y + pad + i * (slot_size + gap)
        else:
            bx = panel_rect.x + pad + i * (slot_size + gap)
            by = panel_rect.y + pad
        btn_rects.append(pygame.Rect(bx, by, slot_size, slot_size))

    while True:
        mouse_pos = pygame.mouse.get_pos()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "Q"
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return "Q"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for rect, (promo_code, _) in zip(btn_rects, options):
                    if rect.collidepoint(mouse_pos):
                        return promo_code

        pygame.draw.rect(screen, COLORS[2], panel_rect, border_radius=10)
        pygame.draw.rect(screen, COLORS[1], panel_rect, width=2, border_radius=10)

        for rect, (promo_code, img_key) in zip(btn_rects, options):
            hovered = rect.collidepoint(mouse_pos)
            draw_button(screen, rect, "", btn_font, is_selected=False, is_hovered=hovered)

            if img_key in IMAGES:
                icon = pygame.transform.smoothscale(IMAGES[img_key], (38, 38))
                screen.blit(icon, icon.get_rect(center=rect.center))
            else:
                lbl_surf = btn_font.render(promo_code, True, COLORS[0])
                screen.blit(lbl_surf, lbl_surf.get_rect(center=rect.center))

        clock.tick(MAX_FPS)
        pygame.display.flip()


class EdgeMiniBar:
    def __init__(
        self,
        width,
        height,
        edge="left",
        bar_size=190,
        trigger_px=22,
        speed=0.18,
    ):
        if edge not in ("left", "right", "top", "bottom"):
            raise ValueError("edge must be 'left', 'right', 'top', or 'bottom'")
        self.width = width
        self.height = height
        self.edge = edge
        self.bar_size = bar_size
        self.trigger_px = trigger_px
        self.speed = speed
        self.progress = 0.0
        self.buttons = [
            ("Undo (Z)", "undo"),
            ("Restart (R)", "restart"),
            ("Flip (F)", "flip"),
            ("Menu (M)", "menu"),
            ("Quit (Q)", "quit"),
        ]

    def current_size(self):
        return int(self.progress * self.bar_size)

    def get_panel_rect(self):
        size = self.current_size()
        if size <= 0:
            return pygame.Rect(0, 0, 0, 0)
        if self.edge == "left":
            return pygame.Rect(0, 0, size, self.height)
        if self.edge == "right":
            return pygame.Rect(self.width - size, 0, size, self.height)
        if self.edge == "top":
            return pygame.Rect(0, 0, self.width, size)
        return pygame.Rect(0, self.height - size, self.width, size)

    def get_button_rects(self):
        panel = self.get_panel_rect()
        if self.edge in ("left", "right"):
            if panel.width < 95:
                return []
            count = len(self.buttons)
            gap = 10
            pad_x = 14
            start_y = 60
            btn_h = 38
            btn_w = max(50, panel.width - pad_x * 2)
            items = []
            for i, (label, action) in enumerate(self.buttons):
                y = start_y + i * (btn_h + gap)
                if y + btn_h > self.height - 16:
                    break
                items.append((pygame.Rect(panel.x + pad_x, y, btn_w, btn_h), label, action))
            return items

        if panel.height < 28:
            return []
        count = len(self.buttons)
        gap = 12
        pad_x = 16
        btn_h = min(36, max(20, panel.height - 14))
        total_gaps = gap * (count - 1) + pad_x * 2
        btn_w = max(50, (self.width - total_gaps) // count)
        y = panel.y + (panel.height - btn_h) // 2

        items = []
        for i, (label, action) in enumerate(self.buttons):
            x = panel.x + pad_x + i * (btn_w + gap)
            items.append((pygame.Rect(x, y, btn_w, btn_h), label, action))
        return items

    def update(self, mouse_pos, block_open=False):
        mx, my = mouse_pos
        size = self.current_size()
        in_board_x = 0 <= mx <= self.width
        in_board_y = 0 <= my <= self.height

        if self.edge == "left":
            in_trigger = in_board_y and (mx <= max(self.trigger_px, size))
        elif self.edge == "right":
            trigger_left = self.width - max(self.trigger_px, size)
            in_trigger = in_board_y and (mx >= trigger_left)
        elif self.edge == "top":
            in_trigger = in_board_x and (my <= max(self.trigger_px, size))
        else:
            trigger_top = self.height - max(self.trigger_px, size)
            in_trigger = in_board_x and (my >= trigger_top)

        target = 1.0 if (not block_open and in_trigger) else 0.0
        self.progress += (target - self.progress) * self.speed
        if abs(target - self.progress) < 0.01:
            self.progress = target

    def handle_click(self, pos):
        if self.progress <= 0.05:
            return None
        panel = self.get_panel_rect()
        if not panel.collidepoint(pos):
            return None
        for rect, _, action in self.get_button_rects():
            if rect.collidepoint(pos):
                return action
        return "consume"

    def draw(self, screen, mouse_pos, font):
        if self.progress <= 0.01:
            return
        panel = self.get_panel_rect()
        if panel.width <= 0 or panel.height <= 0:
            return

        surf = pygame.Surface((panel.width, panel.height), pygame.SRCALPHA)
        surf.fill((30, 34, 41, 242))
        screen.blit(surf, panel.topleft)

        border_color = pygame.Color("#769656")
        if self.edge == "left":
            pygame.draw.line(
                screen, border_color, (panel.right - 1, 0), (panel.right - 1, self.height), 2
            )
            if panel.width >= 110:
                title_surf = HEADER_FONT.render("Quick Menu", True, COLORS[0])
                screen.blit(title_surf, (14, 16))
        elif self.edge == "right":
            pygame.draw.line(screen, border_color, (panel.left, 0), (panel.left, self.height), 2)
        elif self.edge == "top":
            pygame.draw.line(
                screen, border_color, (0, panel.bottom - 1), (self.width, panel.bottom - 1), 2
            )
        else:
            pygame.draw.line(screen, border_color, (0, panel.top), (self.width, panel.top), 2)

        for rect, label, _ in self.get_button_rects():
            draw_button(
                screen,
                rect,
                label,
                font,
                is_selected=False,
                is_hovered=rect.collidepoint(mouse_pos),
            )


FILES = "abcdefgh"
RANKS = "87654321"


def sq_to_alg(row, col):
    return f"{FILES[col]}{RANKS[row]}"


def is_side_in_check(gs):
    for attr in ("inCheck", "in_check"):
        val = getattr(gs, attr, None)
        if isinstance(val, bool):
            return val
        if callable(val):
            try:
                return bool(val())
            except TypeError:
                pass
    for attr in ("squareUnderAttack", "isSquareAttacked"):
        fn = getattr(gs, attr, None)
        king_loc = getattr(
            gs, "whiteKingLocation" if gs.whiteToMove else "blackKingLocation", None
        )
        if callable(fn) and king_loc is not None:
            try:
                return bool(fn(king_loc[0], king_loc[1]))
            except TypeError:
                pass
    return False


def format_algebraic_move(
    move, board_before, valid_moves_before, promo_piece=None, is_check=False, is_mate=False
):
    if getattr(move, "isCastleMove", False) or (
        move.pieceMoved[1] == "K" and abs(move.endCol - move.startCol) == 2
    ):
        base = "O-O" if move.endCol > move.startCol else "O-O-O"
    else:
        piece_type = move.pieceMoved[1]
        is_capture = (
            getattr(move, "pieceCaptured", "--") != "--"
            or getattr(move, "isEnpassantMove", False)
            or board_before[move.endRow][move.endCol] != "--"
        )
        dest = sq_to_alg(move.endRow, move.endCol)

        if piece_type == "p":
            start_part = f"{FILES[move.startCol]}x" if is_capture else ""
            base = f"{start_part}{dest}"
        else:
            same_piece_others = [
                m
                for m in valid_moves_before
                if m.pieceMoved == move.pieceMoved
                and (m.startRow, m.startCol) != (move.startRow, move.startCol)
                and (m.endRow, m.endCol) == (move.endRow, move.endCol)
            ]

            disamb = ""
            if same_piece_others:
                same_file = any(m.startCol == move.startCol for m in same_piece_others)
                same_rank = any(m.startRow == move.startRow for m in same_piece_others)
                if not same_file:
                    disamb = FILES[move.startCol]
                elif not same_rank:
                    disamb = RANKS[move.startRow]
                else:
                    disamb = sq_to_alg(move.startRow, move.startCol)

            cap_part = "x" if is_capture else ""
            base = f"{piece_type}{disamb}{cap_part}{dest}"

        if piece_type == "p" and move.endRow in (0, DIMENSION - 1):
            chosen = (
                promo_piece
                or getattr(move, "promotionChoice", None)
                or getattr(move, "promotedTo", None)
                or "Q"
            )
            base += f"={chosen}"

    if is_mate:
        return base + "#"
    if is_check:
        return base + "+"
    return base


def get_move_label(move):
    return getattr(move, "sanNotation", None) or move.getChessNotation()


PIECE_VALUES = {"Q": 9, "R": 5, "B": 3, "N": 3, "p": 1}
PIECE_DISPLAY_ORDER = ["Q", "R", "B", "N", "p"]
STARTING_COUNTS = {"Q": 1, "R": 2, "B": 2, "N": 2, "p": 8}

_CAP_LBL_FONT = None
_CAP_ADV_FONT = None
_CAP_LABEL_SURFS = {}


def _get_capture_fonts():
    global _CAP_LBL_FONT, _CAP_ADV_FONT
    if _CAP_LBL_FONT is None:
        _CAP_LBL_FONT = load_font(14, bold=True)
    if _CAP_ADV_FONT is None:
        _CAP_ADV_FONT = load_font(15, bold=True)
    return _CAP_LBL_FONT, _CAP_ADV_FONT


def _get_side_label_surf(label):
    surf = _CAP_LABEL_SURFS.get(label)
    if surf is None:
        lbl_font, _ = _get_capture_fonts()
        surf = lbl_font.render(label, True, pygame.Color("#A0A8B8"))
        _CAP_LABEL_SURFS[label] = surf
    return surf


def get_captured_and_advantage(board):
    on_board = {
        "w": {k: 0 for k in PIECE_DISPLAY_ORDER},
        "b": {k: 0 for k in PIECE_DISPLAY_ORDER},
    }
    for r in range(DIMENSION):
        row = board[r]
        for c in range(DIMENSION):
            sq = row[c]
            if sq and sq != "--" and len(sq) >= 2:
                side, ptype = sq[0], sq[1]
                if side in on_board and ptype in on_board[side]:
                    on_board[side][ptype] += 1

    captured_by_white = []
    for ptype in PIECE_DISPLAY_ORDER:
        missing = max(0, STARTING_COUNTS.get(ptype, 0) - on_board["b"][ptype])
        if missing:
            captured_by_white.extend([f"b{ptype}"] * missing)

    captured_by_black = []
    for ptype in PIECE_DISPLAY_ORDER:
        missing = max(0, STARTING_COUNTS.get(ptype, 0) - on_board["w"][ptype])
        if missing:
            captured_by_black.extend([f"w{ptype}"] * missing)

    white_material = sum(
        on_board["w"][ptype] * PIECE_VALUES.get(ptype, 0) for ptype in PIECE_DISPLAY_ORDER
    )
    black_material = sum(
        on_board["b"][ptype] * PIECE_VALUES.get(ptype, 0) for ptype in PIECE_DISPLAY_ORDER
    )
    advantage = white_material - black_material
    return captured_by_white, captured_by_black, advantage


def _draw_horizontal_capture_bar(screen, rect, label, pieces, adv_text):
    pygame.draw.rect(screen, COLORS[2], rect)
    lbl_font, adv_font = _get_capture_fonts()

    lbl_surf = _get_side_label_surf(label)
    lbl_y = rect.y + (rect.height - lbl_surf.get_height()) // 2
    screen.blit(lbl_surf, (rect.x + 12, lbl_y))

    icon_size = 28
    step = 18
    start_x = rect.x + 86
    icon_y = rect.y + (rect.height - icon_size) // 2

    for idx, code in enumerate(pieces):
        px = start_x + idx * step
        if px + icon_size > rect.right - 52:
            break
        mini = MINI_ICONS.get(code)
        if mini is not None:
            screen.blit(mini, (px, icon_y))
        elif code in IMAGES:
            icon = pygame.transform.smoothscale(IMAGES[code], (icon_size, icon_size))
            MINI_ICONS[code] = icon
            screen.blit(icon, (px, icon_y))
        else:
            txt = lbl_font.render(code, True, COLORS[0])
            screen.blit(txt, (px, lbl_y))

    if adv_text:
        adv_surf = adv_font.render(adv_text, True, pygame.Color("#88AC62"))
        adv_y = rect.y + (rect.height - adv_surf.get_height()) // 2
        screen.blit(adv_surf, (rect.right - 14 - adv_surf.get_width(), adv_y))


def drawCapturedBars(screen, board):
    cap_white, cap_black, advantage = get_captured_and_advantage(board)
    top_rect = pygame.Rect(0, 0, WIDTH, TOP_BAR_H)
    bottom_rect = pygame.Rect(0, BOARD_TOP + BOARD_SIZE, WIDTH, BOTTOM_BAR_H)

    black_adv = f"+{abs(advantage)}" if advantage < 0 else ""
    white_adv = f"+{advantage}" if advantage > 0 else ""

    _draw_horizontal_capture_bar(screen, top_rect, "Black", cap_black, black_adv)
    _draw_horizontal_capture_bar(screen, bottom_rect, "White", cap_white, white_adv)


def main():
    global FLIPPED_BOARD
    screen = pygame.display.set_mode((WIDTH + MOVE_LOG_PANEL, HEIGHT))
    pygame.display.set_caption("Chess")
    clock = pygame.time.Clock()
    loadImages()

    mini_bar = EdgeMiniBar(width=WIDTH, height=HEIGHT, edge="left")
    mini_bar_font = load_font(15, bold=True)

    menu_choice = show_menu(screen, clock)
    if menu_choice is None:
        pygame.quit()
        return
    playerOne, playerTwo, aiDepth = menu_choice
    FLIPPED_BOARD = bool((not playerOne) and playerTwo)

    gs = ChessEngine.GameState()
    validMoves = gs.getValidMoves() or []
    gameOver = is_game_over(gs)

    moveMade = False
    shouldAnimate = False
    running = True
    sqSelected = ()
    playerClicks = []
    moveLogFont = load_font(16)
    moveLogScrollY = 0
    isDraggingMoveLog = False
    isDraggingScrollbar = False
    scrollbarGrabOffset = 0
    dragStartY = 0
    board_before = None
    moves_before = None
    last_played_move = None
    last_promo = None

    while running:
        humanTurn = (gs.whiteToMove and playerOne) or (not gs.whiteToMove and playerTwo)
        mouse_pos = pygame.mouse.get_pos()
        mini_bar.update(mouse_pos, block_open=(isDraggingMoveLog or isDraggingScrollbar))

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False

            elif e.type == pygame.MOUSEWHEEL:
                if pygame.mouse.get_pos()[0] >= WIDTH:
                    moveLogScrollY += e.y * 36

            elif e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1:
                    location = pygame.mouse.get_pos()

                    bar_action = mini_bar.handle_click(location)
                    if bar_action is not None:
                        sqSelected = ()
                        playerClicks = []
                        if bar_action == "undo":
                            if getattr(gs, "moveLog", None):
                                gs.undoMove()
                                if (playerOne and not playerTwo) or (playerTwo and not playerOne):
                                    if getattr(gs, "moveLog", None):
                                        gs.undoMove()
                                moveMade = True
                                shouldAnimate = False
                        elif bar_action == "restart":
                            gs = ChessEngine.GameState()
                            validMoves = gs.getValidMoves() or []
                            gameOver = is_game_over(gs)
                            moveMade = False
                            shouldAnimate = False
                            moveLogScrollY = 0
                            isDraggingMoveLog = False
                            isDraggingScrollbar = False
                        elif bar_action == "flip":
                            FLIPPED_BOARD = not FLIPPED_BOARD
                        elif bar_action == "menu":
                            menu_choice = show_menu(screen, clock)
                            if menu_choice is None:
                                running = False
                            else:
                                playerOne, playerTwo, aiDepth = menu_choice
                                FLIPPED_BOARD = bool((not playerOne) and playerTwo)
                                gs = ChessEngine.GameState()
                                validMoves = gs.getValidMoves() or []
                                gameOver = is_game_over(gs)
                                moveMade = False
                                shouldAnimate = False
                                moveLogScrollY = 0
                                isDraggingMoveLog = False
                                isDraggingScrollbar = False
                        elif bar_action == "quit":
                            running = False
                        continue

                    if (
                        _scrollbar_track_rect is not None
                        and _scrollbar_thumb_rect is not None
                        and _scrollbar_max_scroll < 0
                        and _scrollbar_track_rect.inflate(10, 4).collidepoint(location)
                    ):
                        isDraggingScrollbar = True
                        isDraggingMoveLog = False
                        sqSelected = ()
                        playerClicks = []
                        if _scrollbar_thumb_rect.inflate(8, 4).collidepoint(location):
                            scrollbarGrabOffset = location[1] - _scrollbar_thumb_rect.y
                        else:
                            scrollbarGrabOffset = _scrollbar_thumb_rect.height // 2
                            moveLogScrollY = _scroll_from_scrollbar_y(
                                location[1], scrollbarGrabOffset
                            )
                        continue

                    if location[0] >= WIDTH:
                        isDraggingMoveLog = True
                        isDraggingScrollbar = False
                        dragStartY = location[1]
                        sqSelected = ()
                        playerClicks = []
                        continue

                    board_bottom = BOARD_TOP + BOARD_SIZE
                    if (
                        not gameOver
                        and humanTurn
                        and 0 <= location[0] < WIDTH
                        and BOARD_TOP <= location[1] < board_bottom
                    ):
                        vcol = location[0] // SQ_SIZE
                        vrow = (location[1] - BOARD_TOP) // SQ_SIZE
                        row, col = from_view_rc(vrow, vcol)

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

            elif e.type == pygame.MOUSEBUTTONUP:
                if e.button == 1:
                    isDraggingMoveLog = False
                    isDraggingScrollbar = False

            elif e.type == pygame.MOUSEMOTION:
                if isDraggingScrollbar:
                    moveLogScrollY = _scroll_from_scrollbar_y(e.pos[1], scrollbarGrabOffset)
                elif isDraggingMoveLog:
                    currentY = e.pos[1]
                    dy = currentY - dragStartY
                    moveLogScrollY += dy
                    dragStartY = currentY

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
                    moveLogScrollY = 0
                    isDraggingMoveLog = False
                    isDraggingScrollbar = False
                elif e.key == pygame.K_f:
                    FLIPPED_BOARD = not FLIPPED_BOARD
                elif e.key == pygame.K_m:
                    menu_choice = show_menu(screen, clock)
                    if menu_choice is None:
                        running = False
                        break
                    playerOne, playerTwo, aiDepth = menu_choice
                    FLIPPED_BOARD = bool((not playerOne) and playerTwo)
                    gs = ChessEngine.GameState()
                    validMoves = gs.getValidMoves() or []
                    gameOver = is_game_over(gs)
                    sqSelected = ()
                    playerClicks = []
                    moveMade = False
                    shouldAnimate = False
                    moveLogScrollY = 0
                    isDraggingMoveLog = False
                    isDraggingScrollbar = False

        if not running:
            break

        if not gameOver and len(playerClicks) == 2:
            move = ChessEngine.Move(playerClicks[0], playerClicks[1], gs.board)
            for valid_move in validMoves:
                if move == valid_move:
                    promo_piece = None
                    is_pawn = valid_move.pieceMoved[1] == "p"
                    reaches_last_rank = valid_move.endRow in (0, DIMENSION - 1)
                    if is_pawn and reaches_last_rank:
                        promo_piece = prompt_pawn_promotion(
                            screen, clock, gs.whiteToMove, valid_move.endRow, valid_move.endCol
                        )
                        if hasattr(valid_move, "promotionChoice"):
                            valid_move.promotionChoice = promo_piece
                        elif hasattr(valid_move, "promotedTo"):
                            valid_move.promotedTo = promo_piece

                    board_before = [row[:] for row in gs.board]
                    moves_before = list(validMoves)
                    last_played_move = valid_move
                    last_promo = promo_piece

                    print(valid_move.getChessNotation())
                    gs.makeMove(valid_move)

                    if is_pawn and reaches_last_rank:
                        side = "w" if valid_move.pieceMoved[0] == "w" else "b"
                        if (
                            gs.board[valid_move.endRow][valid_move.endCol] == f"{side}Q"
                            and promo_piece != "Q"
                        ):
                            gs.board[valid_move.endRow][valid_move.endCol] = f"{side}{promo_piece}"

                    moveMade = True
                    shouldAnimate = True
                    break
            sqSelected = ()
            playerClicks = []

        if not gameOver and not humanTurn and validMoves:
            AIMove = get_ai_move(gs, validMoves, aiDepth)
            if AIMove is not None:
                board_before = [row[:] for row in gs.board]
                moves_before = list(validMoves)
                last_played_move = AIMove
                last_promo = None
                gs.makeMove(AIMove)
                moveMade = True
                shouldAnimate = True

        if moveMade:
            if shouldAnimate and getattr(gs, "moveLog", None):
                animateMove(gs.moveLog[-1], screen, gs.board, clock)
            validMoves = gs.getValidMoves() or []
            gameOver = is_game_over(gs)
            if last_played_move is not None and board_before is not None and moves_before is not None:
                last_played_move.sanNotation = format_algebraic_move(
                    last_played_move,
                    board_before,
                    moves_before,
                    promo_piece=last_promo,
                    is_check=is_side_in_check(gs),
                    is_mate=bool(getattr(gs, "checkMate", False)),
                )
            moveMade = False
            shouldAnimate = False
            moveLogScrollY = -999999

        moveLogScrollY = drawGameState(
            screen, gs, validMoves, sqSelected, gameOver, moveLogFont, moveLogScrollY
        )
        mini_bar.draw(screen, mouse_pos, mini_bar_font)
        clock.tick(MAX_FPS)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()