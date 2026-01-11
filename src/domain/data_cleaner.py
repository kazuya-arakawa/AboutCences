"""データクリーニング処理のドメイン層"""
import pandas as pd
import numpy as np
from typing import List


class DataCleaner:
    """データクリーニング処理を行うクラス"""

    @staticmethod
    def clean_multi_index_columns(df: pd.DataFrame) -> pd.DataFrame:
        """
        マルチインデックスのカラムをクリーニング
        
        Args:
            df: マルチインデックスカラムを持つデータフレーム
        
        Returns:
            カラムがクリーニングされたデータフレーム
        """
        df = df.copy()
        lvl0 = pd.Series(df.columns.get_level_values(0))
        lvl1 = pd.Series(df.columns.get_level_values(1))
        lvl0_clean = lvl0.mask(lvl0.str.contains('Unnamed') | lvl0.isna()).ffill()
        new_columns = []
        for l0, l1 in zip(lvl0_clean, lvl1):
            l1_str = str(l1)
            if l1_str and l1_str not in ['nan', 'None', ''] and not l1_str.startswith('Unnamed'):
                new_columns.append(f"{l0}_{l1}")
            else:
                new_columns.append(l0)
        if not pd.Index(new_columns).is_unique:
            if len(new_columns) >= 3 and new_columns[-1] == '令和2年':
                new_columns[-3:] = ['令和2年_外国人', '令和2年_外国人_総数', '令和2年_外国人_日本人比']
        df.columns = new_columns
        return df

    @staticmethod
    def convert_to_numeric(df: pd.DataFrame, target_columns: List[str]) -> pd.DataFrame:
        """
        指定されたカラムを数値型に一括変換
        
        Args:
            df: 変換対象のデータフレーム
            target_columns: 変換するカラム名のリスト
        
        Returns:
            変換後のデータフレーム
        """
        df = df.copy()
        for col in target_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        return df

    @staticmethod
    def generate_town_key(row: pd.Series) -> str:
        """
        町丁目のキーを生成
        
        Args:
            row: データ行
        
        Returns:
            生成されたキー文字列
        """
        city_code = str(row['市区町村コード'])
        town_code = str(int(float(row['町丁字コード']))) if pd.notna(row['町丁字コード']) else "0"
        zfill_len = 4 if row['地域識別番号'] == 2 else 6
        return city_code + town_code.zfill(zfill_len)
