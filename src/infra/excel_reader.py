"""Excelファイル読み込み処理のインフラストラクチャ層"""
import pandas as pd
import numpy as np
from typing import List, Tuple, Any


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
        """
        df_future = pd.read_excel(path, dtype=str, header=None, engine='openpyxl')
        pop_cols = list(df_future.iloc[3, 0:4]) + list(df_future.iloc[4, 4:11])
        df_future_clean = df_future.iloc[4:, :11].copy()
        df_future_clean.columns = pop_cols
        return df_future_clean
