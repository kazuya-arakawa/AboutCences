"""Excelファイル読み込み処理のインフラストラクチャ層"""
import pandas as pd
import numpy as np
from typing import List, Tuple, Any
from ..config.column_definitions import ExcelReadSettings


class ExcelReader:
    """Excelファイルを読み込むためのリーダークラス"""

    @staticmethod
    def load_census_excel(
        path: str,
        header_indices: List[Tuple[int, slice]],
        data_start_row: int
    ) -> pd.DataFrame:
        """
        複雑なヘッダーを持つ国勢調査Excelを読み込む
        
        Args:
            path: Excelファイルのパス
            header_indices: [(行番号, 列範囲), ...] のリスト
            data_start_row: データが開始する行番号
        
        Returns:
            読み込んだデータフレーム
        """
        df_raw = pd.read_excel(path, header=None, engine='openpyxl')

        # 複数行に分散しているヘッダーを結合してリスト化
        new_columns = []
        for row_idx, col_slice in header_indices:
            new_columns.extend(list(df_raw.iloc[row_idx, col_slice]))

        df = df_raw.iloc[data_start_row:, :len(new_columns)].copy()
        df.columns = new_columns
        return df.replace('-', np.nan)

    @staticmethod
    def load_future_population_excel(path: str) -> pd.DataFrame:
        """
        将来人口予測Excelファイルを読み込む
        
        Args:
            path: Excelファイルのパス
        
        Returns:
            読み込んだデータフレーム
            
        Raises:
            ValueError: データが不足している場合
        """
        df_future = pd.read_excel(path, dtype=str, header=None, engine='openpyxl')
        
        # 設定値から読み込み位置を取得
        row1 = ExcelReadSettings.FUTURE_POP_HEADER_ROW_1
        row2 = ExcelReadSettings.FUTURE_POP_HEADER_ROW_2
        cols1 = ExcelReadSettings.FUTURE_POP_HEADER_COLS_1
        cols2 = ExcelReadSettings.FUTURE_POP_HEADER_COLS_2
        data_start = ExcelReadSettings.FUTURE_POP_DATA_START_ROW
        total_cols = ExcelReadSettings.FUTURE_POP_TOTAL_COLS
        
        # データの存在確認
        if len(df_future) < data_start + 1:
            raise ValueError(f"将来人口予測データが不足しています。最小行数: {data_start + 1}, 実際: {len(df_future)}")
        if df_future.shape[1] < total_cols:
            raise ValueError(f"将来人口予測データの列数が不足しています。最小列数: {total_cols}, 実際: {df_future.shape[1]}")
        
        pop_cols = list(df_future.iloc[row1, cols1]) + list(df_future.iloc[row2, cols2])
        df_future_clean = df_future.iloc[data_start:, :total_cols].copy()
        df_future_clean.columns = pop_cols
        return df_future_clean
