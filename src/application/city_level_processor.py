"""市区町村レベルの将来流入人口計算処理のアプリケーション層"""
import pandas as pd
import numpy as np
from typing import Dict

from ..config.settings import PATHS
from ..config.column_definitions import StandardColumns
from ..infra.excel_reader import ExcelReader
from ..infra.file_writer import FileWriter
from ..infra.data_mapper import DataMapper
from ..infra.data_cleaner import DataCleaner
from ..domain.calculators import FlowRateCalculator


class CityLevelProcessor:
    """市区町村レベルの将来流入人口を計算するユースケース"""

    def __init__(self):
        self.excel_reader = ExcelReader()
        self.file_writer = FileWriter()
        self.data_cleaner = DataCleaner()
        self.calculator = FlowRateCalculator()
        self.data_mapper = DataMapper()

    def process(self) -> pd.DataFrame:
        """
        市区町村レベルの将来流入人口を計算
        
        Returns:
            計算結果のデータフレーム
        """
        # 1. 市町村レベルの転入・転出データの整形
        df_town = self._load_and_process_census_data()

        # 2. 将来人口予測データの処理
        df_future = self._load_and_process_future_population()

        # 3. データ結合と将来推計計算
        df_merged = self._merge_and_calculate(df_town, df_future)

        # 4. 結果の出力
        self.file_writer.write_csv(df_merged, PATHS['output_csv'])
        print(f"処理完了: {PATHS['output_csv']}")

        return df_merged

    def _load_and_process_census_data(self) -> pd.DataFrame:
        """国勢調査データの読み込みと処理"""
        # ヘッダー構成: 9行目の0-5列と、7行目の5列目以降を結合
        df_raw = self.excel_reader.load_census_excel(
            PATHS['census_xlsx'],
            header_indices=[(9, slice(0, 5)), (7, slice(5, None))],
            data_start_row=10
        )

        # 数値変換（データクリーニング）
        df_raw = self.data_cleaner.convert_to_numeric(df_raw, list(df_raw.columns[5:]))
        
        # フィルタリング（インフラ層で実施）
        df_town = self.data_mapper.filter_census_data(df_raw)
        
        # カラム名の標準化（インフラ層で実施）
        df_town = self.data_mapper.map_census_data(df_town)

        # 転出率・分配率の算出（ドメイン層）
        df_town = self.calculator.calculate_flow_rates(df_town)

        # 検算出力
        total_inflow_pool = df_town[StandardColumns.DOMESTIC_INFLOW].sum()
        total_outflow = df_town[StandardColumns.OUTFLOW].sum()
        print(f"検算: 転入ベースプール={total_inflow_pool:.0f}, 転出合計={total_outflow:.0f}")

        return df_town

    def _load_and_process_future_population(self) -> pd.DataFrame:
        """将来人口予測データの読み込みと処理"""
        df_raw = self.excel_reader.load_future_population_excel(PATHS['future_pop_xlsx'])

        # フィルタリング（インフラ層で実施）
        df_future_clean = self.data_mapper.filter_future_population_data(df_raw)
        
        # カラム名の標準化（インフラ層で実施）
        df_future_clean = self.data_mapper.map_future_population_data(df_future_clean)

        return df_future_clean

    def _merge_and_calculate(self, df_town: pd.DataFrame, df_future: pd.DataFrame) -> pd.DataFrame:
        """データ結合と将来推計計算"""
        # 標準化されたカラム名で結合
        df_merged = pd.merge(
            df_town, df_future,
            left_on=StandardColumns.REGION_CODE,
            right_on=StandardColumns.REGION_CODE,
            how='inner'
        ).fillna(0)

        # 各年の将来流入人口を計算（ドメイン層）
        years = [2020 + i * 5 for i in range(7)]
        df_merged = self.calculator.calculate_future_inflow_by_year(df_merged, years)

        return df_merged
