"""データマッピング処理のインフラストラクチャ層

データソース固有のカラム名を標準化されたカラム名にマッピングし、
ドメイン層がデータソースの詳細に依存しないようにします。
"""
import pandas as pd
from typing import Dict, List, Optional
from ..config.config import ColumnDefinitions

# 後方互換性のためのエイリアス
StandardColumns = ColumnDefinitions.StandardColumns
CENSUS_COLUMN_MAPPING = ColumnDefinitions.CENSUS_COLUMN_MAPPING
REQUIRED_CENSUS_COLUMNS = ColumnDefinitions.REQUIRED_CENSUS_COLUMNS
REQUIRED_FUTURE_POPULATION_COLUMNS = ColumnDefinitions.REQUIRED_FUTURE_POPULATION_COLUMNS
FilterConditions = ColumnDefinitions.FilterConditions
SourceColumns = ColumnDefinitions.SourceColumns


class DataMapper:
    """データマッピング処理を行うクラス"""
    
    @staticmethod
    def map_census_data(df: pd.DataFrame) -> pd.DataFrame:
        """
        国勢調査データを標準化されたカラム名にマッピング
        
        Args:
            df: 生の国勢調査データフレーム
            
        Returns:
            標準化されたカラム名を持つデータフレーム
            
        Raises:
            ValueError: 必須カラムが存在しない場合
        """
        df = df.copy()
        
        # カラム名のマッピングと数値変換
        mapped_columns = {}
        for source_col, standard_col in CENSUS_COLUMN_MAPPING.items():
            if source_col in df.columns:
                df[standard_col] = pd.to_numeric(df[source_col], errors='coerce').fillna(0)
                mapped_columns[standard_col] = True
        
        # 地域名のマッピング（カラム名が異なる可能性があるため柔軟に対応）
        if SourceColumns.REGION_NAME_RAW in df.columns:
            df[StandardColumns.REGION_NAME] = df[SourceColumns.REGION_NAME_RAW]
        elif StandardColumns.REGION_NAME not in df.columns:
            raise ValueError(f"地域名カラムが見つかりません。利用可能なカラム: {list(df.columns)[:10]}")
        
        # 地域名コードの生成
        df[StandardColumns.REGION_CODE] = df[StandardColumns.REGION_NAME].astype(str).str[:5]
        
        # 国内からの転入者の計算
        if StandardColumns.TOTAL_INFLOW in df.columns and StandardColumns.FOREIGN_INFLOW in df.columns:
            df[StandardColumns.DOMESTIC_INFLOW] = (
                df[StandardColumns.TOTAL_INFLOW] - df[StandardColumns.FOREIGN_INFLOW]
            )
        else:
            raise ValueError(
                f"転入者データが不足しています。"
                f"必要: {StandardColumns.TOTAL_INFLOW}, {StandardColumns.FOREIGN_INFLOW}"
            )
        
        # 必須カラムの存在確認
        DataMapper.validate_columns(df, REQUIRED_CENSUS_COLUMNS, "国勢調査データ")
        
        # 数値型カラムの型チェック
        numeric_columns = [
            StandardColumns.TOTAL_INFLOW,
            StandardColumns.OUTFLOW,
            StandardColumns.FOREIGN_INFLOW,
            StandardColumns.POPULATION,
            StandardColumns.DOMESTIC_INFLOW,
        ]
        DataMapper.validate_numeric_columns(df, numeric_columns, "国勢調査データ")
        
        return df
    
    @staticmethod
    def filter_census_data(df: pd.DataFrame) -> pd.DataFrame:
        """
        国勢調査データをフィルタリング
        
        Args:
            df: データフレーム
            
        Returns:
            フィルタリング後のデータフレーム
        """
        df = df.copy()
        
        # フィルタリング条件の構築
        conditions = []
        
        if SourceColumns.GENDER in df.columns:
            conditions.append(df[SourceColumns.GENDER] == FilterConditions.GENDER_TOTAL)
        if SourceColumns.AGE in df.columns:
            conditions.append(df[SourceColumns.AGE] == FilterConditions.AGE_TOTAL)
        if SourceColumns.REGION_ID in df.columns:
            conditions.append(~df[SourceColumns.REGION_ID].isin(FilterConditions.REGION_ID_EXCLUDE))
        
        if conditions:
            combined_condition = conditions[0]
            for condition in conditions[1:]:
                combined_condition = combined_condition & condition
            df = df[combined_condition].copy()
        
        return df
    
    @staticmethod
    def map_future_population_data(df: pd.DataFrame) -> pd.DataFrame:
        """
        将来人口予測データを標準化されたカラム名にマッピング
        
        Args:
            df: 生の将来人口予測データフレーム
            
        Returns:
            標準化されたカラム名を持つデータフレーム
            
        Raises:
            ValueError: 必須カラムが存在しない場合
        """
        df = df.copy()
        
        # コードカラムのマッピング
        if SourceColumns.CODE in df.columns:
            df[StandardColumns.REGION_CODE] = df[SourceColumns.CODE].astype(str).str.zfill(5)
        elif StandardColumns.REGION_CODE not in df.columns:
            raise ValueError(f"コードカラムが見つかりません。利用可能なカラム: {list(df.columns)[:10]}")
        
        # 必須カラムの存在確認
        DataMapper.validate_columns(df, REQUIRED_FUTURE_POPULATION_COLUMNS, "将来人口予測データ")
        
        # 地域コードを明示的に文字列型に変換（object型の文字列カラムを処理）
        if StandardColumns.REGION_CODE in df.columns:
            # object型の場合は文字列に変換
            if df[StandardColumns.REGION_CODE].dtype == 'object':
                df[StandardColumns.REGION_CODE] = df[StandardColumns.REGION_CODE].astype(str)
            # 数値型の場合は文字列に変換
            elif pd.api.types.is_numeric_dtype(df[StandardColumns.REGION_CODE]):
                df[StandardColumns.REGION_CODE] = df[StandardColumns.REGION_CODE].astype(str)
            # 文字列型でない場合はエラー
            elif not pd.api.types.is_string_dtype(df[StandardColumns.REGION_CODE]):
                raise ValueError(
                    f"地域コードカラム '{StandardColumns.REGION_CODE}' の型が不正です。"
                    f"型: {df[StandardColumns.REGION_CODE].dtype}"
                )
        
        return df
    
    @staticmethod
    def filter_future_population_data(df: pd.DataFrame) -> pd.DataFrame:
        """
        将来人口予測データをフィルタリング
        
        Args:
            df: データフレーム
            
        Returns:
            フィルタリング後のデータフレーム
        """
        df = df.copy()
        
        if SourceColumns.CITY_TYPE in df.columns:
            df = df[~df[SourceColumns.CITY_TYPE].isin(FilterConditions.CITY_TYPE_EXCLUDE)].copy()
        
        return df
    
    @staticmethod
    def validate_columns(df: pd.DataFrame, required_columns: List[str], context: str = "") -> None:
        """
        データフレームに必須カラムが存在することを確認
        
        Args:
            df: データフレーム
            required_columns: 必須カラム名のリスト
            context: エラーメッセージに含めるコンテキスト情報
            
        Raises:
            ValueError: 必須カラムが存在しない場合
        """
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            context_msg = f" ({context})" if context else ""
            raise ValueError(
                f"必須カラムが不足しています{context_msg}: {missing_columns}\n"
                f"利用可能なカラム: {list(df.columns)[:20]}"
            )
    
    @staticmethod
    def validate_numeric_columns(df: pd.DataFrame, numeric_columns: List[str], context: str = "") -> None:
        """
        指定されたカラムが数値型であることを確認
        
        Args:
            df: データフレーム
            numeric_columns: 数値型であるべきカラム名のリスト
            context: エラーメッセージに含めるコンテキスト情報
            
        Raises:
            ValueError: カラムが存在しない、または数値型でない場合
        """
        # 存在確認
        missing_columns = [col for col in numeric_columns if col not in df.columns]
        if missing_columns:
            context_msg = f" ({context})" if context else ""
            raise ValueError(
                f"数値型チェック対象のカラムが存在しません{context_msg}: {missing_columns}"
            )
        
        # 型チェック
        non_numeric_columns = []
        for col in numeric_columns:
            if col in df.columns:
                # 数値型（int, float）または数値に変換可能な文字列型をチェック
                if not pd.api.types.is_numeric_dtype(df[col]):
                    # 文字列型の場合、数値に変換可能かチェック
                    try:
                        pd.to_numeric(df[col], errors='raise')
                    except (ValueError, TypeError):
                        non_numeric_columns.append(col)
        
        if non_numeric_columns:
            context_msg = f" ({context})" if context else ""
            raise ValueError(
                f"数値型でないカラムが存在します{context_msg}: {non_numeric_columns}\n"
                f"型情報: {[(col, str(df[col].dtype)) for col in non_numeric_columns]}"
            )
