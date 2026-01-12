"""データクリーニング処理のインフラストラクチャ層"""
import pandas as pd
import numpy as np
from typing import List
from ..config.config import ColumnDefinitions, InfrastructureSettings

SourceColumns = ColumnDefinitions.SourceColumns
TownKeySettings = InfrastructureSettings.TownKeySettings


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
            
        Raises:
            ValueError: 必須カラムが存在しない場合
        """
        # 必須カラムの存在確認
        required_cols = [SourceColumns.CITY_CODE, SourceColumns.TOWN_CODE, SourceColumns.REGION_ID]
        missing_cols = [col for col in required_cols if col not in row.index]
        if missing_cols:
            raise ValueError(f"町丁目キー生成に必要なカラムが不足しています: {missing_cols}")
        
        city_code = str(row[SourceColumns.CITY_CODE])
        town_code = str(int(float(row[SourceColumns.TOWN_CODE]))) if pd.notna(row[SourceColumns.TOWN_CODE]) else TownKeySettings.DEFAULT_TOWN_CODE
        
        # 地域識別番号によるzfill長さの決定
        region_id = row.get(SourceColumns.REGION_ID, None)
        if pd.notna(region_id) and region_id == 2:
            zfill_len = TownKeySettings.REGION_ID_2_ZFILL
        else:
            zfill_len = TownKeySettings.REGION_ID_OTHER_ZFILL
        
        return city_code + town_code.zfill(zfill_len)
