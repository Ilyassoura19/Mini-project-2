"""Search strategies for checkers: Minimax, Alpha-Beta, and ordered Alpha-Beta."""

from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Tuple

from GameBoard import GameBoard
from OtherStuff import OtherStuff


class SearchToolBox:
    """Provides move-selection algorithms with time and depth constraints."""

    def __init__(self, BoardTool: GameBoard) -> None:
        """Receives the board/rules object used for search expansion."""
        self.BoardTool = BoardTool

    def ContractSearchSettings(
        self, StrategyChoice: str, TimeLimitSeconds: int, PlyDepth: int
    ) -> Dict[str, Any]:
        """Normalizes search settings to the assignment's allowed ranges."""
        return OtherStuff.ValidateSearchConstraints(
            StrategyChoice=StrategyChoice,
            TimeLimitSeconds=TimeLimitSeconds,
            PlyDepth=PlyDepth,
        )

    def ChooseAgentMove(
        self,
        GameState: List[List[str]],
        AgentColor: str,
        StrategyName: str,
        TimeLimitSeconds: int,
        PlyDepth: int,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Selects the bot move using iterative deepening under time/depth limits."""
        StartTime = time.perf_counter()
        DeadlineTime = StartTime + float(TimeLimitSeconds)

        UseAlphaBeta = StrategyName in ("AlphaBeta", "AlphaBetaOrdered")
        UseOrdering = StrategyName == "AlphaBetaOrdered"

        OrderingMethod = "None"
        if UseOrdering:
            OrderingMethod = "CaptureFirstThenPromotionThenCenter"

        BestMoveData: Dict[str, Any] = {}
        BestScoreValue = -math.inf
        BestSearchStats = OtherStuff.CreateSearchStats(StrategyName, OrderingMethod)
        BestCompletedDepth = 0
        WasTimedOut = False

        for SearchDepth in range(1, PlyDepth + 1):
            if time.perf_counter() >= DeadlineTime:
                WasTimedOut = True
                break

            CurrentSearchStats = OtherStuff.CreateSearchStats(StrategyName, OrderingMethod)
            try:
                CurrentScore, CurrentMove = self.SearchRoot(
                    GameState=GameState,
                    CurrentPlayer=AgentColor,
                    AgentColor=AgentColor,
                    SearchDepth=SearchDepth,
                    SearchStats=CurrentSearchStats,
                    DeadlineTime=DeadlineTime,
                    UseAlphaBeta=UseAlphaBeta,
                    UseOrdering=UseOrdering,
                )
            except TimeoutError:
                WasTimedOut = True
                break

            if CurrentMove:
                BestMoveData = CurrentMove
                BestScoreValue = CurrentScore
                BestSearchStats = CurrentSearchStats
                BestCompletedDepth = SearchDepth

        if not BestMoveData:
            LegalMoveList = self.BoardTool.GenerateAllLegalMoves(GameState, AgentColor)
            if LegalMoveList:
                BestMoveData = LegalMoveList[0]
            else:
                BestMoveData = {}

        TimeSpent = time.perf_counter() - StartTime
        OtherStuff.FinalizeSearchStats(
            SearchStats=BestSearchStats,
            TimeSpentSeconds=TimeSpent,
            CompletedDepth=BestCompletedDepth,
            WasTimedOut=WasTimedOut,
        )

        if BestScoreValue in (math.inf, -math.inf):
            BestSearchStats["EstimatedTimeComplexity"] = "O(terminal)"

        return BestMoveData, BestSearchStats

    def SearchRoot(
        self,
        GameState: List[List[str]],
        CurrentPlayer: str,
        AgentColor: str,
        SearchDepth: int,
        SearchStats: Dict[str, Any],
        DeadlineTime: float,
        UseAlphaBeta: bool,
        UseOrdering: bool,
    ) -> Tuple[float, Dict[str, Any]]:
        """Explores root children and returns the best action for the agent."""
        self.CheckSearchDeadline(DeadlineTime)
        OtherStuff.RegisterExpandedState(SearchStats, CurrentDepth=0)

        LegalMoveList = self.BoardTool.GenerateAllLegalMoves(GameState, CurrentPlayer)
        OtherStuff.RegisterGeneratedStates(
            SearchStats,
            NumberGenerated=len(LegalMoveList),
            CurrentDepth=0,
        )

        if not LegalMoveList:
            return -100000.0, {}

        OrderedMoveList = self.OrderMoveList(
            GameState=GameState,
            MoveList=LegalMoveList,
            PlayerColor=CurrentPlayer,
            SearchStats=SearchStats,
            UseOrdering=UseOrdering,
        )

        BestScoreValue = -math.inf
        BestMoveData = OrderedMoveList[0]
        AlphaValue = -math.inf
        BetaValue = math.inf
        OpponentColor = OtherStuff.GetOpponentColor(CurrentPlayer)

        for MoveIndex, MoveData in enumerate(OrderedMoveList):
            self.CheckSearchDeadline(DeadlineTime)
            OtherStuff.ConsumeFringeState(SearchStats)
            ChildState = self.BoardTool.ApplyMoveToState(GameState, MoveData)
            ChildValue = self.SearchNode(
                GameState=ChildState,
                CurrentPlayer=OpponentColor,
                AgentColor=AgentColor,
                DepthRemaining=SearchDepth - 1,
                CurrentDepth=1,
                AlphaValue=AlphaValue,
                BetaValue=BetaValue,
                SearchStats=SearchStats,
                DeadlineTime=DeadlineTime,
                UseAlphaBeta=UseAlphaBeta,
                UseOrdering=UseOrdering,
            )

            if ChildValue > BestScoreValue:
                BestScoreValue = ChildValue
                BestMoveData = MoveData

            if UseAlphaBeta:
                AlphaValue = max(AlphaValue, BestScoreValue)
                if AlphaValue >= BetaValue:
                    RemainingNodes = len(OrderedMoveList) - MoveIndex - 1
                    OtherStuff.RegisterPruningEvent(
                        SearchStats=SearchStats,
                        DepthLevel=0,
                        RemainingNodes=RemainingNodes,
                        AlphaValue=AlphaValue,
                        BetaValue=BetaValue,
                        CutoffIndex=MoveIndex,
                        TotalChildren=len(OrderedMoveList),
                        IsOrderedSearch=UseOrdering,
                    )
                    break

        return BestScoreValue, BestMoveData

    def SearchNode(
        self,
        GameState: List[List[str]],
        CurrentPlayer: str,
        AgentColor: str,
        DepthRemaining: int,
        CurrentDepth: int,
        AlphaValue: float,
        BetaValue: float,
        SearchStats: Dict[str, Any],
        DeadlineTime: float,
        UseAlphaBeta: bool,
        UseOrdering: bool,
    ) -> float:
        """Recursively evaluates a minimax node with optional alpha-beta pruning."""
        self.CheckSearchDeadline(DeadlineTime)
        OtherStuff.RegisterExpandedState(SearchStats, CurrentDepth=CurrentDepth)

        if DepthRemaining <= 0:
            return self.BoardTool.EvaluateGameStateForPlayer(GameState, AgentColor)

        LegalMoveList = self.BoardTool.GenerateAllLegalMoves(GameState, CurrentPlayer)
        if not LegalMoveList:
            if CurrentPlayer == AgentColor:
                return -100000.0 + CurrentDepth
            return 100000.0 - CurrentDepth

        OtherStuff.RegisterGeneratedStates(
            SearchStats,
            NumberGenerated=len(LegalMoveList),
            CurrentDepth=CurrentDepth,
        )

        OrderedMoveList = self.OrderMoveList(
            GameState=GameState,
            MoveList=LegalMoveList,
            PlayerColor=CurrentPlayer,
            SearchStats=SearchStats,
            UseOrdering=UseOrdering,
        )

        OpponentColor = OtherStuff.GetOpponentColor(CurrentPlayer)

        if CurrentPlayer == AgentColor:
            NodeValue = -math.inf
            for MoveIndex, MoveData in enumerate(OrderedMoveList):
                self.CheckSearchDeadline(DeadlineTime)
                OtherStuff.ConsumeFringeState(SearchStats)
                ChildState = self.BoardTool.ApplyMoveToState(GameState, MoveData)
                ChildValue = self.SearchNode(
                    GameState=ChildState,
                    CurrentPlayer=OpponentColor,
                    AgentColor=AgentColor,
                    DepthRemaining=DepthRemaining - 1,
                    CurrentDepth=CurrentDepth + 1,
                    AlphaValue=AlphaValue,
                    BetaValue=BetaValue,
                    SearchStats=SearchStats,
                    DeadlineTime=DeadlineTime,
                    UseAlphaBeta=UseAlphaBeta,
                    UseOrdering=UseOrdering,
                )
                NodeValue = max(NodeValue, ChildValue)

                if UseAlphaBeta:
                    AlphaValue = max(AlphaValue, NodeValue)
                    if AlphaValue >= BetaValue:
                        RemainingNodes = len(OrderedMoveList) - MoveIndex - 1
                        OtherStuff.RegisterPruningEvent(
                            SearchStats=SearchStats,
                            DepthLevel=CurrentDepth,
                            RemainingNodes=RemainingNodes,
                            AlphaValue=AlphaValue,
                            BetaValue=BetaValue,
                            CutoffIndex=MoveIndex,
                            TotalChildren=len(OrderedMoveList),
                            IsOrderedSearch=UseOrdering,
                        )
                        break

            return NodeValue

        NodeValue = math.inf
        for MoveIndex, MoveData in enumerate(OrderedMoveList):
            self.CheckSearchDeadline(DeadlineTime)
            OtherStuff.ConsumeFringeState(SearchStats)
            ChildState = self.BoardTool.ApplyMoveToState(GameState, MoveData)
            ChildValue = self.SearchNode(
                GameState=ChildState,
                CurrentPlayer=OpponentColor,
                AgentColor=AgentColor,
                DepthRemaining=DepthRemaining - 1,
                CurrentDepth=CurrentDepth + 1,
                AlphaValue=AlphaValue,
                BetaValue=BetaValue,
                SearchStats=SearchStats,
                DeadlineTime=DeadlineTime,
                UseAlphaBeta=UseAlphaBeta,
                UseOrdering=UseOrdering,
            )
            NodeValue = min(NodeValue, ChildValue)

            if UseAlphaBeta:
                BetaValue = min(BetaValue, NodeValue)
                if AlphaValue >= BetaValue:
                    RemainingNodes = len(OrderedMoveList) - MoveIndex - 1
                    OtherStuff.RegisterPruningEvent(
                        SearchStats=SearchStats,
                        DepthLevel=CurrentDepth,
                        RemainingNodes=RemainingNodes,
                        AlphaValue=AlphaValue,
                        BetaValue=BetaValue,
                        CutoffIndex=MoveIndex,
                        TotalChildren=len(OrderedMoveList),
                        IsOrderedSearch=UseOrdering,
                    )
                    break

        return NodeValue

    def OrderMoveList(
        self,
        GameState: List[List[str]],
        MoveList: List[Dict[str, Any]],
        PlayerColor: str,
        SearchStats: Dict[str, Any],
        UseOrdering: bool,
    ) -> List[Dict[str, Any]]:
        """Orders moves by tactical priority when ordered alpha-beta is selected."""
        if not UseOrdering or len(MoveList) <= 1:
            return MoveList

        OriginalSignature = [
            (
                MoveData["StartLine"],
                MoveData["StartColumn"],
                MoveData["EndLine"],
                MoveData["EndColumn"],
            )
            for MoveData in MoveList
        ]

        ScoredMoveList: List[Tuple[float, Dict[str, Any]]] = []
        for MoveData in MoveList:
            PriorityScore = self.ScoreMoveForOrdering(GameState, MoveData, PlayerColor)
            ScoredMoveList.append((PriorityScore, MoveData))

        ScoredMoveList.sort(key=lambda ScorePair: ScorePair[0], reverse=True)
        OrderedMoveList = [MovePair[1] for MovePair in ScoredMoveList]

        OrderedSignature = [
            (
                MoveData["StartLine"],
                MoveData["StartColumn"],
                MoveData["EndLine"],
                MoveData["EndColumn"],
            )
            for MoveData in OrderedMoveList
        ]

        ReorderedNodes = 0
        for SignatureIndex in range(len(OriginalSignature)):
            if OriginalSignature[SignatureIndex] != OrderedSignature[SignatureIndex]:
                ReorderedNodes += 1

        OtherStuff.RegisterOrderingActivity(
            SearchStats,
            ComparedNodes=len(MoveList),
            ReorderedNodes=ReorderedNodes,
        )

        return OrderedMoveList

    def ScoreMoveForOrdering(
        self,
        GameState: List[List[str]],
        MoveData: Dict[str, Any],
        PlayerColor: str,
    ) -> float:
        """Computes a fast tactical score used for node ordering."""
        StartLine = MoveData["StartLine"]
        StartColumn = MoveData["StartColumn"]
        EndLine = MoveData["EndLine"]
        EndColumn = MoveData["EndColumn"]

        PieceValue = GameState[StartLine][StartColumn]
        CaptureCount = len(MoveData["CapturedPieces"])
        PromotionBonus = 300.0 if MoveData["PromotesToKing"] else 0.0
        KingBonus = 35.0 if self.BoardTool.IsKingPiece(PieceValue) else 0.0
        CenterBonus = 10.0 if (2 <= EndLine <= 5 and 2 <= EndColumn <= 5) else 0.0
        CaptureBonus = 500.0 + (CaptureCount * 120.0) if CaptureCount > 0 else 0.0

        AdvanceBonus = 0.0
        if PlayerColor == "Bot":
            AdvanceBonus = EndLine * 6.0
        else:
            AdvanceBonus = (self.BoardTool.BoardSize - 1 - EndLine) * 6.0

        return CaptureBonus + PromotionBonus + KingBonus + CenterBonus + AdvanceBonus

    def CheckSearchDeadline(self, DeadlineTime: float) -> None:
        """Raises TimeoutError when the active move exceeds contracted time."""
        if time.perf_counter() >= DeadlineTime:
            raise TimeoutError("Search time limit reached")
