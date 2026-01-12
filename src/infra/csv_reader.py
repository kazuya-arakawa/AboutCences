"""CSVファイル読み込み処理のインフラストラクチャ層"""
import pandas as pd
import numpy as np
import glob
import os
from typing import List, Optional
from ..config.column_definitions import SourceColumns, FilterConditions


class CsvReader:
    """CSVファイルを読み込むためのリーダークラス"""

    @staticmethod
    def read_csv(path: str, encoding: str = 'utf-8', **kwargs) -> pd.DataFrame:
        """
        CSVファイルを読み込む
        
        Args:
            path: CSVファイルのパス
            encoding: エンコーディング
            **kwargs: pandas.read_csvに渡す追加引数
        
        Returns:
            読み込んだデータフレーム
        """
        return pd.read_csv(path, encoding=encoding, **kwargs)

    @staticmethod
    def load_machi_chome_actual(path: str) -> pd.DataFrame:
        """
        町丁目の実績データを読み込む
        
        Args:
            path: CSVファイルのパス
        
        Returns:
            keyと2020年流入実績を含むデータフレーム
            
        Raises:
            ValueError: 必須カラムが存在しない場合
        """
        df = pd.read_csv(path, encoding='cp932', skiprows=3)
        df.iloc[:, 12:] = df.iloc[:, 12:].apply(pd.to_numeric, errors='coerce')
        
        # 必須カラムの存在確認
        required_cols = [
            SourceColumns.GENDER,
            SourceColumns.CITY_CODE,
            SourceColumns.TOWN_CODE,
            SourceColumns.WITHIN_CITY,
            SourceColumns.WITHIN_PREFECTURE,
            SourceColumns.FROM_OTHER_PREFECTURE
        ]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(
                f"町丁目実績データに必須カラムが不足しています: {missing_cols}\n"
                f"利用可能なカラム: {list(df.columns)[:20]}"
            )
        
        # フィルタリング
        df = df[df[SourceColumns.GENDER] == FilterConditions.GENDER_TOTAL_JP].copy()
        
        # キー生成
        df['key'] = df[SourceColumns.CITY_CODE].astype(str) + df[SourceColumns.TOWN_CODE].astype(str)
        
        # 流入実績の計算
        target_cols = [
            SourceColumns.WITHIN_CITY,
            SourceColumns.WITHIN_PREFECTURE,
            SourceColumns.FROM_OTHER_PREFECTURE
        ]
        df['2020年流入実績'] = df[target_cols].sum(axis=1)
        
        return df[['key', '2020年流入実績']]

    @staticmethod
    def load_town_future_population_files(
        input_dir: str,
        area: str,
        prefix: str = '人口・世帯予測結果_'
    ) -> Optional[pd.DataFrame]:
        """
        町丁目将来人口予測CSVファイル群を読み込む
        
        Args:
            input_dir: 入力ディレクトリ
            area: 都道府県名
            prefix: ファイル名のプレフィックス
        
        Returns:
            結合されたデータフレーム、ファイルが見つからない場合はNone
        """
        search_pattern = os.path.join(input_dir, "*.csv")
        file_list = glob.glob(search_pattern)
        if not file_list:
            print(f"❌ ファイルが見つかりません: {input_dir}")
            return None

        all_dfs = []
        full_prefix = f'{prefix}{area}'
        for file_path in file_list:
            try:
                city_name = os.path.basename(file_path).replace(full_prefix, '').replace('.csv', '')
                df = pd.read_csv(file_path, header=[0, 1], encoding='CP932')
                # clean_multi_index_columnsはdomainサービスに移動
                df.insert(4, '市区町村名', city_name)
                all_dfs.append(df)
            except Exception as e:
                print(f"⚠️ エラー発生 ({os.path.basename(file_path)}): {e}")

        if not all_dfs:
            return None

        combined_df = pd.concat(all_dfs, ignore_index=True)
        return combined_df
