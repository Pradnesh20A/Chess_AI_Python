#
# The Chess AI class
#
# Author: A.Pradnesh(19MIS0131)
# Enhanced with PST and MVV-LVA move ordering
#

from enums import Player

class chess_ai:
    def __init__(self):
        self.piece_values = {
            "k": 10000,
            "q": 900,
            "r": 500,
            "b": 330,
            "n": 320,
            "p": 100
        }

        # Piece-Square Tables (PST) from White's perspective
        # Row 0 is the top of the board (Black's back rank), Row 7 is the bottom (White's back rank)
        
        self.knight_scores = [
            [-50,-40,-30,-30,-30,-30,-40,-50],
            [-40,-20,  0,  0,  0,  0,-20,-40],
            [-30,  0, 10, 15, 15, 10,  0,-30],
            [-30,  5, 15, 20, 20, 15,  5,-30],
            [-30,  0, 15, 20, 20, 15,  0,-30],
            [-30,  5, 10, 15, 15, 10,  5,-30],
            [-40,-20,  0,  5,  5,  0,-20,-40],
            [-50,-40,-30,-30,-30,-30,-40,-50]
        ]

        self.bishop_scores = [
            [-20,-10,-10,-10,-10,-10,-10,-20],
            [-10,  0,  0,  0,  0,  0,  0,-10],
            [-10,  0,  5, 10, 10,  5,  0,-10],
            [-10,  5,  5, 10, 10,  5,  5,-10],
            [-10,  0, 10, 10, 10, 10,  0,-10],
            [-10, 10, 10, 10, 10, 10, 10,-10],
            [-10,  5,  0,  0,  0,  0,  5,-10],
            [-20,-10,-10,-10,-10,-10,-10,-20]
        ]

        self.rook_scores = [
            [  0,  0,  0,  0,  0,  0,  0,  0],
            [  5, 10, 10, 10, 10, 10, 10,  5],
            [ -5,  0,  0,  0,  0,  0,  0, -5],
            [ -5,  0,  0,  0,  0,  0,  0, -5],
            [ -5,  0,  0,  0,  0,  0,  0, -5],
            [ -5,  0,  0,  0,  0,  0,  0, -5],
            [ -5,  0,  0,  0,  0,  0,  0, -5],
            [  0,  0,  0,  5,  5,  0,  0,  0]
        ]

        self.queen_scores = [
            [-20,-10,-10, -5, -5,-10,-10,-20],
            [-10,  0,  0,  0,  0,  0,  0,-10],
            [-10,  0,  5,  5,  5,  5,  0,-10],
            [ -5,  0,  5,  5,  5,  5,  0, -5],
            [  0,  0,  5,  5,  5,  5,  0, -5],
            [-10,  5,  5,  5,  5,  5,  0,-10],
            [-10,  0,  5,  0,  0,  0,  0,-10],
            [-20,-10,-10, -5, -5,-10,-10,-20]
        ]

        self.pawn_scores = [
            [  0,  0,  0,  0,  0,  0,  0,  0],
            [ 50, 50, 50, 50, 50, 50, 50, 50],
            [ 10, 10, 20, 30, 30, 20, 10, 10],
            [  5,  5, 10, 25, 25, 10,  5,  5],
            [  0,  0,  0, 20, 20,  0,  0,  0],
            [  5, -5,-10,  0,  0,-10, -5,  5],
            [  5, 10, 10,-20,-20, 10, 10,  5],
            [  0,  0,  0,  0,  0,  0,  0,  0]
        ]

        self.king_scores = [
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-30,-40,-40,-50,-50,-40,-40,-30],
            [-20,-30,-30,-40,-40,-30,-30,-20],
            [-10,-20,-20,-20,-20,-20,-20,-10],
            [ 20, 20,  0,  0,  0,  0, 20, 20],
            [ 20, 30, 10,  0,  0, 10, 30, 20]
        ]

    def get_best_move(self, game_state, depth, is_white):
        best_move = None
        if is_white:
            max_eval = -float("inf")
            alpha = -float("inf")
            beta = float("inf")
            for move in self.order_moves(game_state.get_all_legal_moves(Player.PLAYER_1), game_state):
                game_state.move_piece(move[0], move[1], skip_validation=True)
                evaluation = self.minimax(game_state, depth - 1, alpha, beta, False)
                game_state.undo_move()
                if evaluation > max_eval:
                    max_eval = evaluation
                    best_move = move
                alpha = max(alpha, evaluation)
                if beta <= alpha:
                    break
            return best_move
        else:
            min_eval = float("inf")
            alpha = -float("inf")
            beta = float("inf")
            for move in self.order_moves(game_state.get_all_legal_moves(Player.PLAYER_2), game_state):
                game_state.move_piece(move[0], move[1], skip_validation=True)
                evaluation = self.minimax(game_state, depth - 1, alpha, beta, True)
                game_state.undo_move()
                if evaluation < min_eval:
                    min_eval = evaluation
                    best_move = move
                beta = min(beta, evaluation)
                if beta <= alpha:
                    break
            return best_move

    def order_moves(self, moves, game_state):
        def move_score(move):
            start_row, start_col = move[0]
            end_row, end_col = move[1]
            attacker = game_state.get_piece(start_row, start_col)
            victim = game_state.get_piece(end_row, end_col)
            
            if victim != Player.EMPTY and victim is not None:
                # MVV-LVA logic (Most Valuable Victim - Least Valuable Attacker)
                attacker_val = self.piece_values.get(attacker.get_name(), 0)
                victim_val = self.piece_values.get(victim.get_name(), 0)
                # Ensure captures are evaluated before non-captures
                return 10000 + victim_val - attacker_val
            return 0
            
        return sorted(moves, key=move_score, reverse=True)

    def minimax(self, game_state, depth, alpha, beta, is_maximizing_white):
        csc = game_state.checkmate_stalemate_checker()
        if csc == 0: # White lost (Black checkmate)
            return -5000000 + (10 - depth) # prefer faster mates
        elif csc == 1: # Black lost (White checkmate)
            return 5000000 - (10 - depth)
        elif csc == 2: # Stalemate
            return 0
        
        if depth == 0:
            return self.evaluate_board(game_state)
            
        if is_maximizing_white:
            max_eval = -float("inf")
            for move in self.order_moves(game_state.get_all_legal_moves(Player.PLAYER_1), game_state):
                game_state.move_piece(move[0], move[1], skip_validation=True)
                evaluation = self.minimax(game_state, depth - 1, alpha, beta, False)
                game_state.undo_move()
                max_eval = max(max_eval, evaluation)
                alpha = max(alpha, evaluation)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = float("inf")
            for move in self.order_moves(game_state.get_all_legal_moves(Player.PLAYER_2), game_state):
                game_state.move_piece(move[0], move[1], skip_validation=True)
                evaluation = self.minimax(game_state, depth - 1, alpha, beta, True)
                game_state.undo_move()
                min_eval = min(min_eval, evaluation)
                beta = min(beta, evaluation)
                if beta <= alpha:
                    break
            return min_eval

    def evaluate_board(self, game_state):
        evaluation_score = 0
        for row in range(8):
            for col in range(8):
                piece = game_state.get_piece(row, col)
                if piece != Player.EMPTY and piece is not None:
                    name = piece.get_name()
                    base_val = self.piece_values.get(name, 0)
                    positional_val = 0
                    
                    is_white = (piece.get_player() == Player.PLAYER_1)
                    
                    # Fetch correct positional score table
                    table = None
                    if name == "p": table = self.pawn_scores
                    elif name == "n": table = self.knight_scores
                    elif name == "b": table = self.bishop_scores
                    elif name == "r": table = self.rook_scores
                    elif name == "q": table = self.queen_scores
                    elif name == "k": table = self.king_scores
                    
                    if table is not None:
                        if is_white:
                            # White's perspective is native to the table
                            positional_val = table[row][col]
                        else:
                            # Black's perspective is mirrored across rows
                            positional_val = table[7 - row][col]
                    
                    if is_white:
                        evaluation_score += (base_val + positional_val)
                    else:
                        evaluation_score -= (base_val + positional_val)
                        
        return evaluation_score
