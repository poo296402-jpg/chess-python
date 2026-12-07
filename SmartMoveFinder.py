import random

pieceScore = {"K": 0, "Q": 9, "R": 5, "B": 3, "N": 3, "p": 1}
CHECKMATE = 1000
STALEMATE = 0
DEPTH = 3
nextMove = None


def findRandomMove(validMoves):
    if not validMoves:
        return None
    return random.choice(validMoves)


def orderMoves(validMoves):
    def movePriority(move):
        captured = getattr(move, "pieceCaptured", "--")
        moved = getattr(move, "pieceMoved", "--")
        score = 0
        if captured != "--":
            # MVV-LVA: prioritize capturing high-value pieces with low-value pieces
            score += 10 * pieceScore.get(captured[1], 0) - pieceScore.get(moved[1], 0)
        if getattr(move, "isPawnPromotion", False):
            score += 8
        return score

    random.shuffle(validMoves)
    validMoves.sort(key=movePriority, reverse=True)
    return validMoves


def findBestMove(gs, validMoves, depth=DEPTH):
    return findBestMoveNegaMaxAlphaBeta(gs, validMoves, depth)


def findBestMoveMinMax(gs, validMoves):
    global nextMove
    nextMove = None
    random.shuffle(validMoves)
    findMoveMinMax(gs, validMoves, DEPTH, gs.whiteToMove)
    return nextMove


def findMoveMinMax(gs, validMoves, depth, whiteToMove):
    global nextMove
    if depth == 0:
        return scoreBoard(gs)

    if whiteToMove:
        maxScore = -CHECKMATE
        for move in validMoves:
            gs.makeMove(move)
            nextMoves = gs.getValidMoves()
            score = findMoveMinMax(gs, nextMoves, depth - 1, False)
            if score > maxScore:
                maxScore = score
                if depth == DEPTH:
                    nextMove = move
            gs.undoMove()
        return maxScore

    else:
        minScore = CHECKMATE
        for move in validMoves:
            gs.makeMove(move)
            nextMoves = gs.getValidMoves()
            score = findMoveMinMax(gs, nextMoves, depth - 1, True)
            if score < minScore:
                minScore = score
                if depth == DEPTH:
                    nextMove = move
            gs.undoMove()
        return minScore

def findBestMoveNegaMaxAlphaBeta(gs, validMoves, depth=DEPTH):
    global nextMove
    nextMove = None
    if not validMoves:
        return None
    orderMoves(validMoves)
    turnMultiplier = 1 if gs.whiteToMove else -1
    findMoveNegaMaxAlphaBeta(
        gs, validMoves, depth, -CHECKMATE, CHECKMATE, turnMultiplier, depth
    )
    return nextMove


def findMoveNegaMaxAlphaBeta(
    gs, validMoves, depth, alpha, beta, turnMultiplier, maxDepth=DEPTH
):
    global nextMove
    if getattr(gs, "checkMate", False) or getattr(gs, "staleMate", False):
        return turnMultiplier * scoreBoard(gs)

    if depth == 0:
        return turnMultiplier * scoreBoard(gs)

    if not validMoves:
        return turnMultiplier * scoreBoard(gs)

    maxScore = -CHECKMATE
    for move in validMoves:
        gs.makeMove(move)
        if depth > 1:
            nextMoves = orderMoves(gs.getValidMoves())
        else:
            nextMoves = []
        score = -findMoveNegaMaxAlphaBeta(
            gs, nextMoves, depth - 1, -beta, -alpha, -turnMultiplier, maxDepth
        )
        if score > maxScore:
            maxScore = score
            if depth == maxDepth:
                nextMove = move
        gs.undoMove()

        if maxScore > alpha:
            alpha = maxScore
        if alpha >= beta:
            break

    return maxScore


def scoreBoard(gs):
    if gs.checkMate:
        if gs.whiteToMove:
            return -CHECKMATE  # Black wins
        else:
            return CHECKMATE  # White wins
    elif gs.staleMate:
        return STALEMATE

    score = 0
    for row in gs.board:
        for square in row:
            if square != "--":
                if square[0] == "w":
                    score += pieceScore[square[1]]
                elif square[0] == "b":
                    score -= pieceScore[square[1]]
    return score