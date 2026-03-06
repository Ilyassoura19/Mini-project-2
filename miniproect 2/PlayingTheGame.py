"""Interactive text application to play human-vs-bot checkers."""

from __future__ import annotations

import time
from typing import Any, Dict, List

from GameBoard import GameBoard
from OtherStuff import OtherStuff
from SearchToolBox import SearchToolBox


class PlayingTheGame:
    """Coordinates user interaction, game progression, and analytics reporting."""

    def __init__(self) -> None:
        """Initializes the main game controller and required tool classes."""
        self.BoardTool = GameBoard()
        self.SearchTool = SearchToolBox(self.BoardTool)
        self.SearchSettings = {
            "StrategyName": "AlphaBetaOrdered",
            "TimeLimitSeconds": 2,
            "PlyDepth": 5,
            "OrderingMethod": "CaptureFirstThenPromotionThenCenter",
        }

    def StartingMoveLocation(self, X: int, Y: int) -> Dict[str, int]:
        """Creates the user-selected source coordinate identifier."""
        return OtherStuff.CreateMoveLocation(X, Y)

    def TargetingMoveLocation(self, X: int, Y: int) -> Dict[str, int]:
        """Creates the user-selected destination coordinate identifier."""
        return OtherStuff.CreateMoveLocation(X, Y)

    def ConfigureSearchContract(self) -> None:
        """Collects and validates strategy/time/depth values from the user."""
        print("\nChoose search strategy S:")
        print("  1 -> Minimax")
        print("  2 -> Alpha-Beta Pruning")
        print("  3 -> Alpha-Beta Pruning with ordering of nodes")

        StrategyChoice = input("Enter S (1/2/3): ").strip()
        TimeLimitInput = self.ReadIntegerInput(
            PromptText="Enter T (1 to 3 seconds): ",
            FallbackValue=2,
        )
        PlyDepthInput = self.ReadIntegerInput(
            PromptText="Enter P (5 to 9 plies): ",
            FallbackValue=5,
        )

        self.SearchSettings = self.SearchTool.ContractSearchSettings(
            StrategyChoice=StrategyChoice,
            TimeLimitSeconds=TimeLimitInput,
            PlyDepth=PlyDepthInput,
        )

        print("\nSearch contract loaded:")
        print(
            f"  S={self.SearchSettings['StrategyName']} | "
            f"T={self.SearchSettings['TimeLimitSeconds']}s | "
            f"P={self.SearchSettings['PlyDepth']}"
        )

    def ReadIntegerInput(self, PromptText: str, FallbackValue: int) -> int:
        """Reads one integer from input with safe fallback handling."""
        UserText = input(PromptText).strip()
        try:
            return int(UserText)
        except ValueError:
            print(f"Invalid numeric input. Using default: {FallbackValue}")
            return FallbackValue

    def PlayHumanVsBotGame(self) -> None:
        """Runs the main game loop until one side wins."""
        print("Checkers Bot - Mini Project No. 2")
        print("Human uses WHITE pieces (w/W) and starts first.")
        print("Bot uses BLACK pieces (b/B).")

        self.ConfigureSearchContract()

        GameState = self.BoardTool.CreateInitialState()
        AnalyticsLedger = OtherStuff.CreateAnalyticsLedger()
        HumanMoveNumber = 0
        BotMoveNumber = 0

        while True:
            print("\nCurrent Board")
            print(self.BoardTool.DisplayBoardState(GameState))

            WinnerColor = self.BoardTool.DetermineWinner(GameState)
            if WinnerColor != "None":
                print(f"\nGame Over. Winner: {WinnerColor}")
                break

            HumanMoveNumber += 1
            GameState, HumanMoveAnalytics = self.ExecuteHumanTurn(
                GameState=GameState,
                MoveNumber=HumanMoveNumber,
            )
            OtherStuff.AddMoveAnalytics(
                AnalyticsLedger=AnalyticsLedger,
                PlayerColor="Human",
                MoveAnalytics=HumanMoveAnalytics,
            )
            print("\nHuman Move Analytics")
            print(OtherStuff.DisplaySingleMoveAnalytics(HumanMoveAnalytics))

            WinnerColor = self.BoardTool.DetermineWinner(GameState)
            if WinnerColor != "None":
                print("\nCurrent Board")
                print(self.BoardTool.DisplayBoardState(GameState))
                print(f"\nGame Over. Winner: {WinnerColor}")
                break

            BotMoveNumber += 1
            GameState, BotMoveAnalytics = self.ExecuteBotTurn(
                GameState=GameState,
                MoveNumber=BotMoveNumber,
            )
            OtherStuff.AddMoveAnalytics(
                AnalyticsLedger=AnalyticsLedger,
                PlayerColor="Bot",
                MoveAnalytics=BotMoveAnalytics,
            )
            print("\nBot Move Analytics")
            print(OtherStuff.DisplaySingleMoveAnalytics(BotMoveAnalytics))

        print("\nFinal Cumulative Analytics")
        print(OtherStuff.DisplayCumulativeAnalytics(AnalyticsLedger))

    def ExecuteHumanTurn(
        self,
        GameState: List[List[str]],
        MoveNumber: int,
    ) -> Any:
        """Handles one full human move input, validation, and application."""
        DecisionStartTime = time.perf_counter()
        HumanSearchStats = OtherStuff.CreateSearchStats(
            StrategyName="HumanInputValidation",
            OrderingMethod="UserProvidedMove",
        )
        OtherStuff.RegisterExpandedState(HumanSearchStats, CurrentDepth=0)

        LegalMoveList = self.BoardTool.GenerateAllLegalMoves(GameState, "Human")
        OtherStuff.RegisterGeneratedStates(
            SearchStats=HumanSearchStats,
            NumberGenerated=len(LegalMoveList),
            CurrentDepth=0,
        )

        if not LegalMoveList:
            OtherStuff.FinalizeSearchStats(HumanSearchStats, 0.0, 0, False)
            EmptyMoveData = OtherStuff.CreateMoveData(0, 0, 0, 0, [], [[0, 0]], False)
            return GameState, OtherStuff.BuildMoveAnalytics("Human", MoveNumber, EmptyMoveData, HumanSearchStats)

        ChosenMoveData = self.CollectValidHumanMove(LegalMoveList)
        UpdatedGameState = self.BoardTool.ApplyMoveToState(GameState, ChosenMoveData)

        TimeSpent = time.perf_counter() - DecisionStartTime
        OtherStuff.FinalizeSearchStats(
            SearchStats=HumanSearchStats,
            TimeSpentSeconds=TimeSpent,
            CompletedDepth=1,
            WasTimedOut=False,
        )

        MoveAnalytics = OtherStuff.BuildMoveAnalytics(
            PlayerColor="Human",
            MoveNumber=MoveNumber,
            MoveData=ChosenMoveData,
            SearchStats=HumanSearchStats,
        )
        return UpdatedGameState, MoveAnalytics

    def CollectValidHumanMove(self, LegalMoveList: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Collects one legal move from user using requested location identifiers."""
        print("\nYour turn (white). Enter source and destination coordinates.")
        print("Format reminder: Line=Row number, Column=Column number, both from 1 to 8.")

        while True:
            StartingLine = self.ReadIntegerInput("Starting line: ", -1)
            StartingColumn = self.ReadIntegerInput("Starting column: ", -1)
            TargetingLine = self.ReadIntegerInput("Target line: ", -1)
            TargetingColumn = self.ReadIntegerInput("Target column: ", -1)

            StartingMoveLocation = self.StartingMoveLocation(
                X=StartingLine - 1,
                Y=StartingColumn - 1,
            )
            TargetingMoveLocation = self.TargetingMoveLocation(
                X=TargetingLine - 1,
                Y=TargetingColumn - 1,
            )

            if not self.BoardTool.IsInsideBoard(StartingMoveLocation["X"], StartingMoveLocation["Y"]):
                print("Starting location is outside board. Try again.")
                continue
            if not self.BoardTool.IsInsideBoard(TargetingMoveLocation["X"], TargetingMoveLocation["Y"]):
                print("Target location is outside board. Try again.")
                continue

            MatchingMoves: List[Dict[str, Any]] = []
            for MoveData in LegalMoveList:
                if (
                    MoveData["StartLine"] == StartingMoveLocation["X"]
                    and MoveData["StartColumn"] == StartingMoveLocation["Y"]
                    and MoveData["EndLine"] == TargetingMoveLocation["X"]
                    and MoveData["EndColumn"] == TargetingMoveLocation["Y"]
                ):
                    MatchingMoves.append(MoveData)

            if not MatchingMoves:
                print("Illegal move for current state. Here are some legal moves:")
                self.DisplayMoveHints(LegalMoveList)
                continue

            if len(MatchingMoves) == 1:
                return MatchingMoves[0]

            print("Multiple capture paths exist for that source/target. Choose one option index:")
            for OptionIndex, MoveData in enumerate(MatchingMoves, start=1):
                PathText = " -> ".join(
                    f"({PathStep[0] + 1},{PathStep[1] + 1})"
                    for PathStep in MoveData["VisitedPath"]
                )
                print(f"  {OptionIndex}. {PathText}")

            ChosenOption = self.ReadIntegerInput("Option number: ", 1)
            if 1 <= ChosenOption <= len(MatchingMoves):
                return MatchingMoves[ChosenOption - 1]
            print("Invalid option index. Try entering the move again.")

    def DisplayMoveHints(self, LegalMoveList: List[Dict[str, Any]]) -> None:
        """Displays a compact sample of legal moves to guide user input."""
        PreviewCount = min(12, len(LegalMoveList))
        for HintIndex in range(PreviewCount):
            MoveText = OtherStuff.DescribeMove(LegalMoveList[HintIndex])
            print(f"  - {MoveText}")
        if len(LegalMoveList) > PreviewCount:
            print(f"  ... and {len(LegalMoveList) - PreviewCount} more legal moves")

    def ExecuteBotTurn(
        self,
        GameState: List[List[str]],
        MoveNumber: int,
    ) -> Any:
        """Runs one bot move decision and applies the selected move."""
        print("\nBot is thinking...")
        SelectedMoveData, BotSearchStats = self.SearchTool.ChooseAgentMove(
            GameState=GameState,
            AgentColor="Bot",
            StrategyName=self.SearchSettings["StrategyName"],
            TimeLimitSeconds=self.SearchSettings["TimeLimitSeconds"],
            PlyDepth=self.SearchSettings["PlyDepth"],
        )

        if not SelectedMoveData:
            print("Bot has no legal move.")
            EmptyMoveData = OtherStuff.CreateMoveData(0, 0, 0, 0, [], [[0, 0]], False)
            MoveAnalytics = OtherStuff.BuildMoveAnalytics(
                PlayerColor="Bot",
                MoveNumber=MoveNumber,
                MoveData=EmptyMoveData,
                SearchStats=BotSearchStats,
            )
            return GameState, MoveAnalytics

        UpdatedGameState = self.BoardTool.ApplyMoveToState(GameState, SelectedMoveData)
        print(f"Bot move: {OtherStuff.DescribeMove(SelectedMoveData)}")
        print(f"Complexity: {OtherStuff.ComputeComplexityLine(BotSearchStats)}")

        MoveAnalytics = OtherStuff.BuildMoveAnalytics(
            PlayerColor="Bot",
            MoveNumber=MoveNumber,
            MoveData=SelectedMoveData,
            SearchStats=BotSearchStats,
        )
        return UpdatedGameState, MoveAnalytics


if __name__ == "__main__":
    GameRunner = PlayingTheGame()
    GameRunner.PlayHumanVsBotGame()
