"""Board state representation, move generation, and rule enforcement for checkers."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from OtherStuff import OtherStuff


class GameBoard:
    """Represents and manipulates checkers game states."""

    def __init__(self) -> None:
        """Initializes constants used across game-state operations."""
        self.BoardSize = 8
        self.EmptySquare = "."
        self.HumanMan = "w"
        self.HumanKing = "W"
        self.BotMan = "b"
        self.BotKing = "B"

    def CreateInitialState(self) -> List[List[str]]:
        """Creates the standard initial 8x8 checkers setup."""
        GameState = [
            [self.EmptySquare for _ in range(self.BoardSize)]
            for _ in range(self.BoardSize)
        ]

        for LineIndex in range(0, 3):
            for ColumnIndex in range(self.BoardSize):
                if (LineIndex + ColumnIndex) % 2 == 1:
                    GameState[LineIndex][ColumnIndex] = self.BotMan

        for LineIndex in range(5, 8):
            for ColumnIndex in range(self.BoardSize):
                if (LineIndex + ColumnIndex) % 2 == 1:
                    GameState[LineIndex][ColumnIndex] = self.HumanMan

        return GameState

    def CloneGameState(self, GameState: List[List[str]]) -> List[List[str]]:
        """Returns a deep-enough clone of the board matrix."""
        return [CurrentLine[:] for CurrentLine in GameState]

    def DisplayBoardState(self, GameState: List[List[str]]) -> str:
        """Builds a text-board representation with 1-based coordinates."""
        HeaderLine = "    " + " ".join(str(Value + 1) for Value in range(self.BoardSize))
        BoardLines = [HeaderLine, "   " + "-" * (2 * self.BoardSize - 1)]

        for LineIndex in range(self.BoardSize):
            PieceLine = " ".join(GameState[LineIndex][ColumnIndex] for ColumnIndex in range(self.BoardSize))
            BoardLines.append(f"{LineIndex + 1:>2} | {PieceLine}")

        return "\n".join(BoardLines)

    def IsInsideBoard(self, LineIndex: int, ColumnIndex: int) -> bool:
        """Checks whether a coordinate is inside the 8x8 board."""
        return 0 <= LineIndex < self.BoardSize and 0 <= ColumnIndex < self.BoardSize

    def GetPieceOwner(self, PieceValue: str) -> str:
        """Maps a piece value to its owner label."""
        if PieceValue in (self.HumanMan, self.HumanKing):
            return "Human"
        if PieceValue in (self.BotMan, self.BotKing):
            return "Bot"
        return "None"

    def IsKingPiece(self, PieceValue: str) -> bool:
        """Checks if a piece value corresponds to a king."""
        return PieceValue in (self.HumanKing, self.BotKing)

    def IsPromotionSquare(self, PieceValue: str, LineIndex: int) -> bool:
        """Checks whether a man piece should promote on this landing line."""
        if PieceValue == self.HumanMan and LineIndex == 0:
            return True
        if PieceValue == self.BotMan and LineIndex == self.BoardSize - 1:
            return True
        return False

    def GetMoveDirectionsForPiece(self, PieceValue: str) -> List[Tuple[int, int]]:
        """Returns legal diagonal step directions for one piece type."""
        if PieceValue == self.HumanMan:
            return [(-1, -1), (-1, 1)]
        if PieceValue == self.BotMan:
            return [(1, -1), (1, 1)]
        return [(-1, -1), (-1, 1), (1, -1), (1, 1)]

    def GenerateAllLegalMoves(
        self, GameState: List[List[str]], PlayerColor: str
    ) -> List[Dict[str, Any]]:
        """Generates all legal moves, enforcing mandatory captures globally."""
        CaptureMoveCollection: List[Dict[str, Any]] = []
        SimpleMoveCollection: List[Dict[str, Any]] = []

        for LineIndex in range(self.BoardSize):
            for ColumnIndex in range(self.BoardSize):
                PieceValue = GameState[LineIndex][ColumnIndex]
                if self.GetPieceOwner(PieceValue) != PlayerColor:
                    continue

                PieceCaptureMoves = self.GenerateCaptureMovesForPiece(
                    GameState,
                    LineIndex,
                    ColumnIndex,
                )
                if PieceCaptureMoves:
                    CaptureMoveCollection.extend(PieceCaptureMoves)
                else:
                    PieceSimpleMoves = self.GenerateSimpleMovesForPiece(
                        GameState,
                        LineIndex,
                        ColumnIndex,
                    )
                    SimpleMoveCollection.extend(PieceSimpleMoves)

        return CaptureMoveCollection if CaptureMoveCollection else SimpleMoveCollection

    def GenerateSimpleMovesForPiece(
        self,
        GameState: List[List[str]],
        PieceLine: int,
        PieceColumn: int,
    ) -> List[Dict[str, Any]]:
        """Generates all non-capturing moves for one piece."""
        PieceValue = GameState[PieceLine][PieceColumn]
        MoveCollection: List[Dict[str, Any]] = []

        for DeltaLine, DeltaColumn in self.GetMoveDirectionsForPiece(PieceValue):
            TargetLine = PieceLine + DeltaLine
            TargetColumn = PieceColumn + DeltaColumn
            if not self.IsInsideBoard(TargetLine, TargetColumn):
                continue
            if GameState[TargetLine][TargetColumn] != self.EmptySquare:
                continue

            MoveCollection.append(
                OtherStuff.CreateMoveData(
                    StartLine=PieceLine,
                    StartColumn=PieceColumn,
                    EndLine=TargetLine,
                    EndColumn=TargetColumn,
                    CapturedPieces=[],
                    VisitedPath=[[PieceLine, PieceColumn], [TargetLine, TargetColumn]],
                    PromotesToKing=(
                        self.IsPromotionSquare(PieceValue, TargetLine)
                        and not self.IsKingPiece(PieceValue)
                    ),
                )
            )

        return MoveCollection

    def GenerateCaptureMovesForPiece(
        self,
        GameState: List[List[str]],
        PieceLine: int,
        PieceColumn: int,
    ) -> List[Dict[str, Any]]:
        """Generates all capture chains for one piece using recursion."""
        PieceValue = GameState[PieceLine][PieceColumn]
        CaptureMoveCollection: List[Dict[str, Any]] = []
        self.ExploreCaptureSequences(
            CurrentState=self.CloneGameState(GameState),
            StartLine=PieceLine,
            StartColumn=PieceColumn,
            CurrentLine=PieceLine,
            CurrentColumn=PieceColumn,
            PieceValue=PieceValue,
            CapturedPieces=[],
            VisitedPath=[[PieceLine, PieceColumn]],
            CaptureMoveCollection=CaptureMoveCollection,
        )
        return CaptureMoveCollection

    def ExploreCaptureSequences(
        self,
        CurrentState: List[List[str]],
        StartLine: int,
        StartColumn: int,
        CurrentLine: int,
        CurrentColumn: int,
        PieceValue: str,
        CapturedPieces: List[List[int]],
        VisitedPath: List[List[int]],
        CaptureMoveCollection: List[Dict[str, Any]],
    ) -> None:
        """Recursively explores multi-jump capture paths for one moving piece."""
        FoundFurtherCapture = False

        for DeltaLine, DeltaColumn in self.GetMoveDirectionsForPiece(PieceValue):
            MiddleLine = CurrentLine + DeltaLine
            MiddleColumn = CurrentColumn + DeltaColumn
            LandingLine = CurrentLine + (2 * DeltaLine)
            LandingColumn = CurrentColumn + (2 * DeltaColumn)

            if not self.IsInsideBoard(MiddleLine, MiddleColumn):
                continue
            if not self.IsInsideBoard(LandingLine, LandingColumn):
                continue

            MiddlePiece = CurrentState[MiddleLine][MiddleColumn]
            LandingPiece = CurrentState[LandingLine][LandingColumn]

            if self.GetPieceOwner(MiddlePiece) == "None":
                continue
            if self.GetPieceOwner(MiddlePiece) == self.GetPieceOwner(PieceValue):
                continue
            if LandingPiece != self.EmptySquare:
                continue
            if [MiddleLine, MiddleColumn] in CapturedPieces:
                continue

            FoundFurtherCapture = True
            NextState = self.CloneGameState(CurrentState)
            NextState[CurrentLine][CurrentColumn] = self.EmptySquare
            NextState[MiddleLine][MiddleColumn] = self.EmptySquare

            NextPieceValue = PieceValue
            PromotionHappened = False
            if not self.IsKingPiece(PieceValue) and self.IsPromotionSquare(PieceValue, LandingLine):
                PromotionHappened = True
                if PieceValue == self.HumanMan:
                    NextPieceValue = self.HumanKing
                elif PieceValue == self.BotMan:
                    NextPieceValue = self.BotKing

            NextState[LandingLine][LandingColumn] = NextPieceValue
            NextCapturedPieces = CapturedPieces + [[MiddleLine, MiddleColumn]]
            NextVisitedPath = VisitedPath + [[LandingLine, LandingColumn]]

            if PromotionHappened and not self.IsKingPiece(PieceValue):
                CaptureMoveCollection.append(
                    OtherStuff.CreateMoveData(
                        StartLine=StartLine,
                        StartColumn=StartColumn,
                        EndLine=LandingLine,
                        EndColumn=LandingColumn,
                        CapturedPieces=NextCapturedPieces,
                        VisitedPath=NextVisitedPath,
                        PromotesToKing=True,
                    )
                )
                continue

            self.ExploreCaptureSequences(
                CurrentState=NextState,
                StartLine=StartLine,
                StartColumn=StartColumn,
                CurrentLine=LandingLine,
                CurrentColumn=LandingColumn,
                PieceValue=NextPieceValue,
                CapturedPieces=NextCapturedPieces,
                VisitedPath=NextVisitedPath,
                CaptureMoveCollection=CaptureMoveCollection,
            )

        if not FoundFurtherCapture and CapturedPieces:
            CaptureMoveCollection.append(
                OtherStuff.CreateMoveData(
                    StartLine=StartLine,
                    StartColumn=StartColumn,
                    EndLine=CurrentLine,
                    EndColumn=CurrentColumn,
                    CapturedPieces=CapturedPieces,
                    VisitedPath=VisitedPath,
                    PromotesToKing=(
                        self.IsPromotionSquare(PieceValue, CurrentLine)
                        and not self.IsKingPiece(PieceValue)
                    ),
                )
            )

    def ApplyMoveToState(
        self, GameState: List[List[str]], MoveData: Dict[str, Any]
    ) -> List[List[str]]:
        """Returns a new game state after applying a legal move."""
        NextState = self.CloneGameState(GameState)
        StartLine = MoveData["StartLine"]
        StartColumn = MoveData["StartColumn"]
        EndLine = MoveData["EndLine"]
        EndColumn = MoveData["EndColumn"]
        MovingPiece = NextState[StartLine][StartColumn]

        NextState[StartLine][StartColumn] = self.EmptySquare
        for CapturedLine, CapturedColumn in MoveData["CapturedPieces"]:
            NextState[CapturedLine][CapturedColumn] = self.EmptySquare

        if not self.IsKingPiece(MovingPiece) and self.IsPromotionSquare(MovingPiece, EndLine):
            if MovingPiece == self.HumanMan:
                MovingPiece = self.HumanKing
            elif MovingPiece == self.BotMan:
                MovingPiece = self.BotKing

        NextState[EndLine][EndColumn] = MovingPiece
        return NextState

    def CountPlayerPieces(self, GameState: List[List[str]], PlayerColor: str) -> int:
        """Counts remaining pieces for one side."""
        PieceCount = 0
        for LineIndex in range(self.BoardSize):
            for ColumnIndex in range(self.BoardSize):
                if self.GetPieceOwner(GameState[LineIndex][ColumnIndex]) == PlayerColor:
                    PieceCount += 1
        return PieceCount

    def EvaluateGameStateForBot(self, GameState: List[List[str]]) -> float:
        """Computes heuristic score from the bot perspective."""
        BotScore = 0.0

        for LineIndex in range(self.BoardSize):
            for ColumnIndex in range(self.BoardSize):
                PieceValue = GameState[LineIndex][ColumnIndex]
                PieceOwner = self.GetPieceOwner(PieceValue)
                if PieceOwner == "None":
                    continue

                PieceScore = 0.0
                if PieceValue in (self.BotMan, self.HumanMan):
                    PieceScore += 100.0
                else:
                    PieceScore += 175.0

                if PieceValue == self.BotMan:
                    PieceScore += (LineIndex * 4.0)
                elif PieceValue == self.HumanMan:
                    PieceScore += ((self.BoardSize - 1 - LineIndex) * 4.0)

                if 2 <= LineIndex <= 5 and 2 <= ColumnIndex <= 5:
                    PieceScore += 6.0

                if ColumnIndex in (0, self.BoardSize - 1):
                    PieceScore -= 2.0

                if PieceOwner == "Bot":
                    BotScore += PieceScore
                else:
                    BotScore -= PieceScore

        return BotScore

    def EvaluateGameStateForPlayer(
        self, GameState: List[List[str]], PlayerColor: str
    ) -> float:
        """Computes heuristic score from any player perspective."""
        BotPerspectiveScore = self.EvaluateGameStateForBot(GameState)
        return BotPerspectiveScore if PlayerColor == "Bot" else -BotPerspectiveScore

    def DetermineWinner(self, GameState: List[List[str]]) -> str:
        """Checks whether the game has reached a terminal winner condition."""
        HumanPieces = self.CountPlayerPieces(GameState, "Human")
        BotPieces = self.CountPlayerPieces(GameState, "Bot")

        if HumanPieces == 0 and BotPieces == 0:
            return "Draw"
        if HumanPieces == 0:
            return "Bot"
        if BotPieces == 0:
            return "Human"

        HumanLegalMoves = self.GenerateAllLegalMoves(GameState, "Human")
        BotLegalMoves = self.GenerateAllLegalMoves(GameState, "Bot")

        if not HumanLegalMoves and not BotLegalMoves:
            return "Draw"
        if not HumanLegalMoves:
            return "Bot"
        if not BotLegalMoves:
            return "Human"

        return "None"

    def IsGoalState(self, GameState: List[List[str]]) -> bool:
        """Returns True if winner is no longer None."""
        return self.DetermineWinner(GameState) != "None"
