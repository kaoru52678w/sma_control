#!/usr/bin/env python3

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
import sys
import os

def analyze_pwm_marker_correlation(csv_file):
    
    if not os.path.exists(csv_file):
        print(f"エラー: CSVファイルが見つかりません - {csv_file}")
        return
    
    df = pd.read_csv(csv_file)
    
    print(f"=== PWM-マーカー相関解析（独立開始対応） ===")
    print(f"データファイル: {csv_file}")
    print(f"総フレーム数: {len(df)}")
    
    recording_df = df[df['recording'] == True]
    pwm_df = df[df['arduino_active'] == True]
    
    print(f"録画フレーム数: {len(recording_df)}")
    print(f"PWM制御フレーム数: {len(pwm_df)}")
    
    if len(pwm_df) > 0 and 'time_offset' in pwm_df.columns:
        time_offset = pwm_df['time_offset'].dropna()
        if len(time_offset) > 0:
            avg_offset = time_offset.iloc[0]
            print(f"録画-PWM時刻オフセット: {avg_offset:.6f}秒")
            if avg_offset > 0:
                print(f"  → PWMが録画開始の{avg_offset:.3f}秒後に開始")
            elif avg_offset < 0:
                print(f"  → PWMが録画開始の{abs(avg_offset):.3f}秒前に開始")
            else:
                print("  → 録画とPWMが同時開始")
    
    if len(pwm_df) == 0:
        print("PWM制御データが見つかりません")
        return
        
    print(f"PWM周波数: {pwm_df['pwm_frequency'].iloc[0]:.2f}Hz")
    print(f"PWMデューティ比: {pwm_df['pwm_duty_cycle'].iloc[0]:.2f}")
    
    total_cycles = pwm_df['pwm_cycle_count'].max()
    recording_time = pwm_df['pwm_relative_time'].max()
    actual_frequency = total_cycles / recording_time if recording_time > 0 else 0
    
    print(f"PWM記録時間: {recording_time:.2f}秒")
    print(f"PWMサイクル数: {total_cycles}")
    print(f"実測周波数: {actual_frequency:.3f}Hz")
    
    if len(recording_df) > 0:
        marker_detected = recording_df['detected'].sum()
        detection_rate = marker_detected / len(recording_df) * 100
        print(f"マーカー検出率（録画中）: {detection_rate:.1f}% ({marker_detected}/{len(recording_df)})")
    
    both_active_df = df[(df['recording'] == True) & (df['arduino_active'] == True)]
    if len(both_active_df) > 0:
        print(f"\n同時動作期間: {len(both_active_df)}フレーム")
        pwm_on_frames = both_active_df[both_active_df['pwm_actual'] == True]
        pwm_off_frames = both_active_df[both_active_df['pwm_actual'] == False]
    
    if len(pwm_on_frames) > 0 and len(pwm_off_frames) > 0:
        detection_rate_on = pwm_on_frames['detected'].sum() / len(pwm_on_frames) * 100
        detection_rate_off = pwm_off_frames['detected'].sum() / len(pwm_off_frames) * 100
        
        print(f"\nPWM状態別マーカー検出率:")
        print(f"  PWM ON時:  {detection_rate_on:.1f}% ({len(pwm_on_frames)}フレーム)")
        print(f"  PWM OFF時: {detection_rate_off:.1f}% ({len(pwm_off_frames)}フレーム)")
        
        contingency_table = [
            [pwm_on_frames['detected'].sum(), len(pwm_on_frames) - pwm_on_frames['detected'].sum()],
            [pwm_off_frames['detected'].sum(), len(pwm_off_frames) - pwm_off_frames['detected'].sum()]
        ]
        
        chi2, p_value = stats.chi2_contingency(contingency_table)[:2]
        print(f"  統計的有意性: p={p_value:.4f} ({'有意' if p_value < 0.05 else '非有意'})")
    
    marker_data = both_active_df[both_active_df['detected'] == True] if len(both_active_df) > 0 else pd.DataFrame()
    if len(marker_data) > 0 and 'marker_x' in marker_data.columns:
        print(f"\n=== マーカー位置分析 ===")
        
        if len(marker_data) > 10:
            correlation_x = stats.pearsonr(marker_data['pwm_cycle_phase'], marker_data['marker_x'])
            correlation_y = stats.pearsonr(marker_data['pwm_cycle_phase'], marker_data['marker_y'])
            
            print(f"PWM位相とマーカーX座標の相関: r={correlation_x[0]:.3f}, p={correlation_x[1]:.4f}")
            print(f"PWM位相とマーカーY座標の相関: r={correlation_y[0]:.3f}, p={correlation_y[1]:.4f}")
            
            marker_data = marker_data.copy()
            marker_data['marker_movement'] = np.sqrt(
                (marker_data['marker_x'].diff())**2 + 
                (marker_data['marker_y'].diff())**2
            )
            
            avg_movement_on = marker_data[marker_data['pwm_actual'] == True]['marker_movement'].mean()
            avg_movement_off = marker_data[marker_data['pwm_actual'] == False]['marker_movement'].mean()
            
            print(f"平均マーカー移動距離:")
            print(f"  PWM ON時:  {avg_movement_on:.2f}pixel")
            print(f"  PWM OFF時: {avg_movement_off:.2f}pixel")
    
    create_timing_plots(df, os.path.dirname(csv_file))
    
    print(f"\n分析完了: グラフを{os.path.dirname(csv_file)}に保存しました")

def create_timing_plots(df, output_dir):
    
    fig, axes = plt.subplots(4, 1, figsize=(15, 12))
    
    recording_df = df[df['recording'] == True]
    pwm_df = df[df['arduino_active'] == True]
    
    axes[0].fill_between(df['timestamp'], 0, df['recording'], alpha=0.3, color='blue', label='録画中')
    axes[0].fill_between(df['timestamp'], 0, df['arduino_active'], alpha=0.3, color='red', label='PWM制御中')
    axes[0].set_ylabel('制御状態')
    axes[0].set_title('録画とPWM制御のタイミング')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    both_active_df = df[(df['recording'] == True) & (df['arduino_active'] == True)]
    if len(both_active_df) > 0:
        time_axis = both_active_df['video_relative_time']
        axes[1].plot(time_axis, both_active_df['pwm_actual'], 'r-', linewidth=2, label='PWM信号')
        axes[1].scatter(time_axis, both_active_df['detected'], c='blue', s=10, alpha=0.6, label='マーカー検出')
        axes[1].set_ylabel('PWM/検出状態')
        axes[1].set_title('PWM信号とマーカー検出（同時動作期間）')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        axes[2].plot(time_axis, both_active_df['pwm_cycle_phase'], 'g-', linewidth=1)
        axes[2].set_ylabel('PWM位相 (0-1)')
        axes[2].set_title('PWM位相変化')
        axes[2].grid(True, alpha=0.3)
        
        marker_data = both_active_df[both_active_df['detected'] == True]
        if len(marker_data) > 0 and 'marker_x' in marker_data.columns:
            scatter = axes[3].scatter(marker_data['video_relative_time'], marker_data['marker_x'], 
                           c=marker_data['pwm_actual'], cmap='RdYlBu', s=20, alpha=0.7)
            axes[3].set_ylabel('マーカーX座標')
            axes[3].set_title('マーカー位置とPWM状態')
            cbar = plt.colorbar(scatter, ax=axes[3])
            cbar.set_label('PWM状態')
    
    axes[3].set_xlabel('録画開始からの時間 (秒)')
    axes[3].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
    plot_file = f"{output_dir}/pwm_analysis_{timestamp}.png"
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"プロット保存: {plot_file}")

def main():
    if len(sys.argv) < 2:
        print("使用法: python3 pwm_analysis.py <CSVファイル>")
        print("例: python3 pwm_analysis.py output/iphone_sync_log_20231201_123456.csv")
        return
    
    csv_file = sys.argv[1]
    analyze_pwm_marker_correlation(csv_file)

if __name__ == "__main__":
    main()