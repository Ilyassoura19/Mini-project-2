"""Shared helpers for move structures, analytics, and formatting."""

from __future__ import annotations

import math
from typing import Any, Dict, List


class OtherStuff:
    """Utility toolbox used by the other required classes."""

    @staticmethod
    def CreateMoveData(
        StartLine: int,
        StartColumn: int,
        EndLine: int,
        EndColumn: int,
        CapturedPieces: List[List[int]],
        VisitedPath: List[List[int]],
        PromotesToKing: bool,
    ) -> Dict[str, Any]:
        """Builds a normalized move dictionary used by search and gameplay."""
        return {
            "StartLine": StartLine,
            "StartColumn": StartColumn,
            "EndLine": EndLine,
            "EndColumn": EndColumn,
            "CapturedPieces": [PiecePair[:] for PiecePair in CapturedPieces],
            "VisitedPath": [PathStep[:] for PathStep in VisitedPath],
            "PromotesToKing": PromotesToKing,
        }

    @staticmethod
    def CreateMoveLocation(X: int, Y: int) -> Dict[str, int]:
        """Builds a coordinate object for user move location identifiers."""
        return {"X": X, "Y": Y}

    @staticmethod
    def GetOpponentColor(PlayerColor: str) -> str:
        """Returns the opposite side color label."""
        return "Bot" if PlayerColor == "Human" else "Human"

    @staticmethod
    def CreateSearchStats(StrategyName: str, OrderingMethod: str = "None") -> Dict[str, Any]:
        """Creates an analytics structure for one search/move decision."""
        return {
            "StrategyName": StrategyName,
            "ExpandedStates": 0,
            "GeneratedStates": 0,
            "PrunedNodes": 0,
            "PruneMoments": [],
            "OrderingMethod": OrderingMethod,
            "OrderingGain": 0,
            "OrderingComparisons": 0,
            "PeakFringeSize": 0,
            "CurrentFringeSize": 0,
            "PeakSearchDepth": 0,
            "EffectiveBranchingFactor": 0.0,
            "EstimatedTimeComplexity": "N/A",
            "EstimatedSpaceComplexity": "N/A",
            "CompletedDepth": 0,
            "TimeSpentSeconds": 0.0,
            "WasTimedOut": False,
        }

    @staticmethod
    def RegisterExpandedState(SearchStats: Dict[str, Any], CurrentDepth: int) -> None:
        """Registers a node expansion and depth reached by the active search."""
        SearchStats["ExpandedStates"] += 1
        if CurrentDepth > SearchStats["PeakSearchDepth"]:
            SearchStats["PeakSearchDepth"] = CurrentDepth

    @staticmethod
    def RegisterGeneratedStates(
        SearchStats: Dict[str, Any], NumberGenerated: int, CurrentDepth: int
    ) -> None:
        """Registers generated successor states and updates fringe estimate."""
        SearchStats["GeneratedStates"] += NumberGenerated
        SearchStats["CurrentFringeSize"] += NumberGenerated
        SearchStats["PeakFringeSize"] = max(
            SearchStats["PeakFringeSize"],
            SearchStats["CurrentFringeSize"] + max(CurrentDepth, 0),
        )

    @staticmethod
    def ConsumeFringeState(SearchStats: Dict[str, Any]) -> None:
        """Consumes one pending frontier state before recursive exploration."""
        SearchStats["CurrentFringeSize"] = max(0, SearchStats["CurrentFringeSize"] - 1)

    @staticmethod
    def RegisterPruningEvent(
        SearchStats: Dict[str, Any],
        DepthLevel: int,
        RemainingNodes: int,
        AlphaValue: float,
        BetaValue: float,
        CutoffIndex: int,
        TotalChildren: int,
        IsOrderedSearch: bool,
    ) -> None:
        """Registers alpha-beta cutoff details and estimates ordering gain."""
        SearchStats["PrunedNodes"] += max(RemainingNodes, 0)
        if RemainingNodes > 0:
            SearchStats["PruneMoments"].append(
                (
                    f"Depth {DepthLevel}: cutoff at child {CutoffIndex + 1}/{TotalChildren} "
                    f"(alpha={AlphaValue:.2f}, beta={BetaValue:.2f}, pruned={RemainingNodes})"
                )
            )
        if IsOrderedSearch and RemainingNodes > 0 and CutoffIndex <= (TotalChildren // 2):
            SearchStats["OrderingGain"] += RemainingNodes

    @staticmethod
    def RegisterOrderingActivity(
        SearchStats: Dict[str, Any], ComparedNodes: int, ReorderedNodes: int
    ) -> None:
        """Tracks how much move ordering work happened at a node."""
        SearchStats["OrderingComparisons"] += max(ComparedNodes, 0)
        SearchStats["OrderingGain"] += max(ReorderedNodes, 0)

    @staticmethod
    def FinalizeSearchStats(
        SearchStats: Dict[str, Any],
        TimeSpentSeconds: float,
        CompletedDepth: int,
        WasTimedOut: bool,
    ) -> Dict[str, Any]:
        """Finalizes complexity estimates for one move decision."""
        SearchStats["TimeSpentSeconds"] = max(TimeSpentSeconds, 0.0)
        SearchStats["CompletedDepth"] = max(CompletedDepth, 0)
        SearchStats["WasTimedOut"] = WasTimedOut

        if SearchStats["ExpandedStates"] > 0 and SearchStats["CompletedDepth"] > 0:
            SearchStats["EffectiveBranchingFactor"] = SearchStats["GeneratedStates"] / max(
                SearchStats["ExpandedStates"], 1
            )
            BranchFactor = max(SearchStats["EffectiveBranchingFactor"], 1.0)
            SearchStats["EstimatedTimeComplexity"] = f"O({BranchFactor:.2f}^{SearchStats['CompletedDepth']})"
        else:
            SearchStats["EstimatedTimeComplexity"] = "O(1)"

        SearchStats["EstimatedSpaceComplexity"] = f"O({max(SearchStats['PeakFringeSize'], 1)})"
        return SearchStats

    @staticmethod
    def CreateAnalyticsLedger() -> Dict[str, Any]:
        """Creates cumulative analytics storage for both players."""
        return {
            "Human": {
                "Moves": [],
                "Cumulative": {
                    "ExpandedStates": 0,
                    "GeneratedStates": 0,
                    "PrunedNodes": 0,
                    "OrderingGain": 0,
                    "TimeSpentSeconds": 0.0,
                    "PeakFringeSize": 0,
                },
            },
            "Bot": {
                "Moves": [],
                "Cumulative": {
                    "ExpandedStates": 0,
                    "GeneratedStates": 0,
                    "PrunedNodes": 0,
                    "OrderingGain": 0,
                    "TimeSpentSeconds": 0.0,
                    "PeakFringeSize": 0,
                },
            },
        }

    @staticmethod
    def DescribeMove(MoveData: Dict[str, Any]) -> str:
        """Returns a user-friendly 1-based coordinate move description."""
        StartLine = MoveData["StartLine"] + 1
        StartColumn = MoveData["StartColumn"] + 1
        EndLine = MoveData["EndLine"] + 1
        EndColumn = MoveData["EndColumn"] + 1
        CaptureCount = len(MoveData["CapturedPieces"])
        return (
            f"({StartLine},{StartColumn}) -> ({EndLine},{EndColumn}) "
            f"| Captures: {CaptureCount}"
        )

    @staticmethod
    def BuildMoveAnalytics(
        PlayerColor: str,
        MoveNumber: int,
        MoveData: Dict[str, Any],
        SearchStats: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Builds one per-move analytics entry."""
        return {
            "PlayerColor": PlayerColor,
            "MoveNumber": MoveNumber,
            "MoveDescription": OtherStuff.DescribeMove(MoveData),
            "SearchStats": SearchStats,
        }

    @staticmethod
    def AddMoveAnalytics(
        AnalyticsLedger: Dict[str, Any],
        PlayerColor: str,
        MoveAnalytics: Dict[str, Any],
    ) -> None:
        """Adds move analytics to player history and cumulative totals."""
        AnalyticsLedger[PlayerColor]["Moves"].append(MoveAnalytics)
        CumulativeStats = AnalyticsLedger[PlayerColor]["Cumulative"]
        SearchStats = MoveAnalytics["SearchStats"]
        CumulativeStats["ExpandedStates"] += SearchStats["ExpandedStates"]
        CumulativeStats["GeneratedStates"] += SearchStats["GeneratedStates"]
        CumulativeStats["PrunedNodes"] += SearchStats["PrunedNodes"]
        CumulativeStats["OrderingGain"] += SearchStats["OrderingGain"]
        CumulativeStats["TimeSpentSeconds"] += SearchStats["TimeSpentSeconds"]
        CumulativeStats["PeakFringeSize"] = max(
            CumulativeStats["PeakFringeSize"], SearchStats["PeakFringeSize"]
        )

    @staticmethod
    def DisplaySingleMoveAnalytics(MoveAnalytics: Dict[str, Any]) -> str:
        """Formats one move's analytics as a readable multi-line string."""
        SearchStats = MoveAnalytics["SearchStats"]
        PruneSummary = (
            "None"
            if not SearchStats["PruneMoments"]
            else " ; ".join(SearchStats["PruneMoments"][:4])
        )
        TimeoutFlag = "Yes" if SearchStats["WasTimedOut"] else "No"
        return (
            f"Move {MoveAnalytics['MoveNumber']} | {MoveAnalytics['PlayerColor']} | {MoveAnalytics['MoveDescription']}\n"
            f"  Strategy: {SearchStats['StrategyName']} | Depth: {SearchStats['CompletedDepth']} | TimedOut: {TimeoutFlag}\n"
            f"  Expanded: {SearchStats['ExpandedStates']} | Generated: {SearchStats['GeneratedStates']}\n"
            f"  Pruned: {SearchStats['PrunedNodes']} | OrderingMethod: {SearchStats['OrderingMethod']}\n"
            f"  OrderingGain: {SearchStats['OrderingGain']} | OrderingComparisons: {SearchStats['OrderingComparisons']}\n"
            f"  Time: {SearchStats['TimeSpentSeconds']:.4f}s | TimeComplexity: {SearchStats['EstimatedTimeComplexity']}\n"
            f"  SpaceComplexity: {SearchStats['EstimatedSpaceComplexity']} | PeakFringe: {SearchStats['PeakFringeSize']}\n"
            f"  PruneMoments: {PruneSummary}"
        )

    @staticmethod
    def DisplayCumulativeAnalytics(AnalyticsLedger: Dict[str, Any]) -> str:
        """Formats cumulative game analytics for both players."""
        OutputLines: List[str] = []
        for PlayerColor in ["Human", "Bot"]:
            CumulativeStats = AnalyticsLedger[PlayerColor]["Cumulative"]
            MoveCount = len(AnalyticsLedger[PlayerColor]["Moves"])
            OutputLines.append(f"{PlayerColor} Cumulative Analytics ({MoveCount} moves):")
            OutputLines.append(
                f"  ExpandedStates={CumulativeStats['ExpandedStates']} | GeneratedStates={CumulativeStats['GeneratedStates']}"
            )
            OutputLines.append(
                f"  PrunedNodes={CumulativeStats['PrunedNodes']} | OrderingGain={CumulativeStats['OrderingGain']}"
            )
            OutputLines.append(
                f"  TimeSpent={CumulativeStats['TimeSpentSeconds']:.4f}s | PeakFringe={CumulativeStats['PeakFringeSize']}"
            )
        return "\n".join(OutputLines)

    @staticmethod
    def ValidateSearchConstraints(
        StrategyChoice: str, TimeLimitSeconds: int, PlyDepth: int
    ) -> Dict[str, Any]:
        """Normalizes search settings to assignment constraints."""
        StrategyMap = {
            "1": "Minimax",
            "2": "AlphaBeta",
            "3": "AlphaBetaOrdered",
            "minimax": "Minimax",
            "alpha-beta": "AlphaBeta",
            "alphabeta": "AlphaBeta",
            "alpha-beta-pruning": "AlphaBeta",
            "alpha-beta-pruning-with-ordering-of-nodes": "AlphaBetaOrdered",
            "ordering": "AlphaBetaOrdered",
            "ordered": "AlphaBetaOrdered",
        }
        StrategyNormalized = StrategyMap.get(StrategyChoice.strip().lower(), "AlphaBetaOrdered")
        TimeClamped = min(3, max(1, int(TimeLimitSeconds)))
        PlyClamped = min(9, max(5, int(PlyDepth)))

        OrderingMethod = "None"
        if StrategyNormalized == "AlphaBetaOrdered":
            OrderingMethod = "CaptureFirstThenPromotionThenCenter"

        return {
            "StrategyName": StrategyNormalized,
            "TimeLimitSeconds": TimeClamped,
            "PlyDepth": PlyClamped,
            "OrderingMethod": OrderingMethod,
        }

    @staticmethod
    def ComputeComplexityLine(SearchStats: Dict[str, Any]) -> str:
        """Provides one concise complexity line for report screenshots."""
        BranchFactor = SearchStats.get("EffectiveBranchingFactor", 0.0)
        return (
            f"Expanded={SearchStats['ExpandedStates']} | Generated={SearchStats['GeneratedStates']} | "
            f"b~{BranchFactor:.2f} | Time={SearchStats['EstimatedTimeComplexity']} | "
            f"Space={SearchStats['EstimatedSpaceComplexity']}"
        )
