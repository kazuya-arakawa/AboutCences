"""ファイル書き込み処理のインフラストラクチャ層"""
import pandas as pd
import os
from pathlib import Path


class FileWriter:
    """ファイルを書き込むためのライタークラス"""

    @staticmethod
    def write_csv(
        df: pd.DataFrame,
        path: str,
        encoding: str = 'utf-8-sig',
        index: bool = False
    ) -> None:
        """
        CSVファイルに書き込む
        
        Args:
            df: 書き込むデータフレーム
            path: 出力ファイルのパス
            encoding: エンコーディング
            index: インデックスを出力するか
        """
        # ディレクトリが存在しない場合は作成
        os.makedirs(os.path.dirname(path), exist_ok=True)
        df.to_csv(path, index=index, encoding=encoding)
