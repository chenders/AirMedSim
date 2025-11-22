"""
Visualization tools for sensitivity analysis results.

Creates plots for tornado diagrams, confidence intervals, and parameter sweeps.
"""

import logging
from typing import List, Dict, Any, Optional
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from airmedsim.analysis.sensitivity import (
    ReplicationAnalysis,
    SensitivityResult,
    create_tornado_data,
)

logger = logging.getLogger(__name__)


def plot_tornado_diagram(
    sensitivity_results: List[SensitivityResult],
    metric: str = "avg_wait_time",
    title: str = "Parameter Sensitivity Analysis",
    save_path: Optional[str] = None,
):
    """
    Create tornado diagram showing parameter sensitivity.

    Args:
        sensitivity_results: List of SensitivityResult objects
        metric: Metric to display
        title: Plot title
        save_path: Optional path to save figure
    """
    # Get tornado data
    tornado_data = create_tornado_data(sensitivity_results, metric)

    if not tornado_data:
        logger.warning("No tornado data to plot")
        return

    # Create figure
    fig, ax = plt.subplots(figsize=(10, len(tornado_data) * 0.5 + 2))

    # Extract data
    parameters = [d["parameter"] for d in tornado_data]
    low_changes = [d["low_change"] for d in tornado_data]
    high_changes = [d["high_change"] for d in tornado_data]

    # Create horizontal bars
    y_pos = np.arange(len(parameters))

    # Plot bars (negative on left, positive on right)
    for i, (low, high) in enumerate(zip(low_changes, high_changes)):
        # Determine which is lower/higher
        left_val = min(low, high)
        right_val = max(low, high)

        # Negative portion (blue)
        if left_val < 0:
            ax.barh(
                i, abs(min(0, left_val)), left=left_val, height=0.6, color="#2E86AB"
            )

        # Positive portion (red)
        if right_val > 0:
            ax.barh(i, right_val, left=0, height=0.6, color="#A23B72")

    # Customize plot
    ax.set_yticks(y_pos)
    ax.set_yticklabels(parameters)
    ax.set_xlabel(f"Change in {metric.replace('_', ' ').title()} (%)")
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.axvline(x=0, color="black", linewidth=0.8)
    ax.grid(axis="x", alpha=0.3, linestyle="--")

    # Add legend
    blue_patch = mpatches.Patch(color="#2E86AB", label="Decrease")
    red_patch = mpatches.Patch(color="#A23B72", label="Increase")
    ax.legend(handles=[blue_patch, red_patch], loc="lower right")

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        logger.info(f"Tornado diagram saved to {save_path}")

    return fig


def plot_confidence_intervals(
    analysis: ReplicationAnalysis,
    metrics: Optional[List[str]] = None,
    title: str = "Simulation Results with 95% Confidence Intervals",
    save_path: Optional[str] = None,
):
    """
    Plot metrics with confidence intervals.

    Args:
        analysis: ReplicationAnalysis object
        metrics: List of metric names to plot (default: all)
        title: Plot title
        save_path: Optional path to save figure
    """
    if metrics is None:
        metrics = list(analysis.metrics.keys())

    # Filter to only metrics with data
    metrics = [m for m in metrics if analysis.metrics[m]]

    if not metrics:
        logger.warning("No metrics with data to plot")
        return

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 6))

    x_pos = np.arange(len(metrics))
    means = [analysis.metrics[m]["mean"] for m in metrics]
    ci_lowers = [analysis.metrics[m]["ci_lower"] for m in metrics]
    ci_uppers = [analysis.metrics[m]["ci_upper"] for m in metrics]

    # Calculate error bars
    errors_lower = [means[i] - ci_lowers[i] for i in range(len(metrics))]
    errors_upper = [ci_uppers[i] - means[i] for i in range(len(metrics))]

    # Plot bars with error bars
    ax.bar(x_pos, means, color="#4ECDC4", alpha=0.7, label="Mean")
    ax.errorbar(
        x_pos,
        means,
        yerr=[errors_lower, errors_upper],
        fmt="none",
        ecolor="black",
        capsize=5,
        capthick=2,
        label="95% CI",
    )

    # Customize plot
    ax.set_xticks(x_pos)
    ax.set_xticklabels(
        [m.replace("_", " ").title() for m in metrics], rotation=45, ha="right"
    )
    ax.set_ylabel("Value")
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.legend()
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    # Add replication count
    ax.text(
        0.02,
        0.98,
        f"n = {analysis.num_replications} replications",
        transform=ax.transAxes,
        verticalalignment="top",
        bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
    )

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        logger.info(f"Confidence interval plot saved to {save_path}")

    return fig


def plot_parameter_sweep(
    sensitivity_result: SensitivityResult,
    metric: str = "avg_wait_time",
    title: Optional[str] = None,
    save_path: Optional[str] = None,
):
    """
    Plot results of parameter sweep.

    Args:
        sensitivity_result: SensitivityResult object
        metric: Metric to plot
        title: Plot title (default: auto-generated)
        save_path: Optional path to save figure
    """
    if title is None:
        title = f"Effect of {sensitivity_result.parameter_name} on {metric.replace('_', ' ').title()}"

    # Extract data
    param_values = sensitivity_result.varied_values
    metric_values = [m[metric] for m in sensitivity_result.varied_metrics]

    # Create figure
    fig, ax = plt.subplots(figsize=(8, 6))

    # Plot line
    ax.plot(
        param_values,
        metric_values,
        marker="o",
        linewidth=2,
        markersize=8,
        color="#FF6B6B",
    )

    # Highlight base value
    base_idx = 0
    ax.plot(
        param_values[base_idx],
        metric_values[base_idx],
        marker="*",
        markersize=15,
        color="gold",
        label="Base Value",
        zorder=5,
    )

    # Customize plot
    ax.set_xlabel(sensitivity_result.parameter_name.replace("_", " ").title())
    ax.set_ylabel(metric.replace("_", " ").title())
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.grid(alpha=0.3, linestyle="--")
    ax.legend()

    # Add sensitivity index
    ax.text(
        0.02,
        0.98,
        f"Sensitivity Index: {sensitivity_result.sensitivity_index:.3f}",
        transform=ax.transAxes,
        verticalalignment="top",
        bbox=dict(boxstyle="round", facecolor="lightblue", alpha=0.5),
    )

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        logger.info(f"Parameter sweep plot saved to {save_path}")

    return fig


def plot_replication_distribution(
    results: List,
    metric_name: str,
    bins: int = 20,
    title: Optional[str] = None,
    save_path: Optional[str] = None,
):
    """
    Plot distribution of metric values across replications.

    Args:
        results: List of ReplicationResult objects
        metric_name: Name of metric attribute to plot
        bins: Number of histogram bins
        title: Plot title (default: auto-generated)
        save_path: Optional path to save figure
    """
    if title is None:
        title = f"Distribution of {metric_name.replace('_', ' ').title()} Across Replications"

    # Extract metric values
    values = [getattr(r, metric_name) for r in results]

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 6))

    # Plot histogram
    n, bins_edges, patches = ax.hist(
        values, bins=bins, color="#95E1D3", alpha=0.7, edgecolor="black"
    )

    # Add mean line
    mean_val = np.mean(values)
    ax.axvline(
        mean_val,
        color="red",
        linestyle="--",
        linewidth=2,
        label=f"Mean: {mean_val:.2f}",
    )

    # Add median line
    median_val = np.median(values)
    ax.axvline(
        median_val,
        color="blue",
        linestyle="--",
        linewidth=2,
        label=f"Median: {median_val:.2f}",
    )

    # Customize plot
    ax.set_xlabel(metric_name.replace("_", " ").title())
    ax.set_ylabel("Frequency")
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.legend()
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    # Add statistics box
    stats_text = f"n = {len(results)}\nμ = {mean_val:.2f}\nσ = {np.std(values):.2f}"
    ax.text(
        0.98,
        0.98,
        stats_text,
        transform=ax.transAxes,
        verticalalignment="top",
        horizontalalignment="right",
        bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
    )

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        logger.info(f"Distribution plot saved to {save_path}")

    return fig
