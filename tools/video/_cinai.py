"""Shared asynchronous job lifecycle for CinAI video tools."""

from __future__ import annotations

import os
from abc import abstractmethod
from pathlib import Path
from urllib.parse import quote, urljoin

from tools.base_tool import (
    BaseTool,
    Determinism,
    ResourceProfile,
    ResumeSupport,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolStatus,
    ToolTier,
)
from tools.provider_jobs import download, poll, request_json, save_job


API = "https://cinai.app/api/v1"
USD_PER_CREDIT = 0.005


def _call(response: dict) -> dict:
    data = response["data"]
    return {**data, **data["call"]} if "call" in data else data


class CinaiVideo(BaseTool):
    tier = ToolTier.GENERATE
    determinism = Determinism.STOCHASTIC
    capability = "video_generation"
    provider = "cinai"
    runtime = ToolRuntime.API
    stability = ToolStability.BETA
    dependencies = ["env:CINAI_API_KEY"]
    install_instructions = "Configure CINAI_API_KEY for CinAI video calls."
    resource_profile = ResourceProfile(network_required=True)
    resume_support = ResumeSupport.FROM_CHECKPOINT
    model_id: str
    model_label: str
    default_output: str

    def get_status(self):
        return ToolStatus.AVAILABLE if os.environ.get("CINAI_API_KEY") else ToolStatus.UNAVAILABLE

    def get_info(self):
        info = super().get_info()
        info["hosting_provider"] = self.provider
        info["model_catalog"] = {self.model_id: {"routes": dict.fromkeys(self.capabilities, self.model_id)}}
        return info

    def accepts_video_request(self, inputs, *, preview=False):
        """Check selector compatibility without submitting or staging a job."""
        try:
            self.build_request(inputs, preview=preview)
        except ValueError:
            return False
        return True

    @abstractmethod
    def build_request(self, inputs, *, preview=False):
        """Validate and map a request for a specific gateway model."""

    def execute(self, inputs):
        job = inputs.get("resume_job")
        if "resume_job" in inputs and (
            not isinstance(job, dict)
            or job.get("tool") != self.name
            or job.get("model") != self.model_id
            or not isinstance(job.get("operation"), str)
            or job["operation"] not in self.capabilities
            or type(job.get("id")) not in (str, int)
            or not job.get("id")
        ):
            return ToolResult(success=False, error=f"Resume job does not match the CinAI {self.model_label} route")

        try:
            key = os.environ.get("CINAI_API_KEY")
            if not key:
                raise ValueError(self.install_instructions)
            headers = {"Authorization": f"Bearer {key}"}
            if job is None:
                request = self.build_request(inputs)
                submitted = _call(request_json("POST", f"{API}/calls", headers=headers, json=request))
                identifier = submitted.get("id") or submitted.get("call_id")
                if not identifier:
                    raise ValueError("CinAI did not return a call ID. Check active calls before retrying.")
                job = {
                    "id": identifier,
                    "tool": self.name,
                    "model": self.model_id,
                    "operation": inputs.get("operation", "text_to_video"),
                }
                save_job(inputs.get("job_path"), job)
            call_url = f"{API}/calls/{quote(str(job['id']), safe='')}"

            def fetch():
                call = _call(request_json("GET", call_url, headers=headers))
                if call.get("status") == "moderated":
                    return {**call, "status": "failed", "error": "moderated"}
                return call

            result = poll(
                fetch,
                timeout=inputs.get("poll_timeout", 900),
                interval=inputs.get("poll_interval", 5),
            )
            output = result.get("output") or {}
            urls = result.get("result_urls") or result.get("resultUrls")
            if not urls and isinstance(output, dict):
                urls = output.get("result_urls") or output.get("resultUrls")
            if not urls:
                raise ValueError("CinAI call completed without a video URL")
            asset_url = urls[0] if isinstance(urls[0], str) else urls[0].get("url")
            if not asset_url:
                raise ValueError("CinAI returned an empty video URL")
            path = download(urljoin(f"{API}/", asset_url), Path(inputs.get("output_path") or self.default_output))
            credits = result.get("credits_charged")
            return ToolResult(
                success=True,
                data={
                    "model": self.model_id,
                    "provider": self.provider,
                    "operation": job["operation"],
                    "output": path,
                    "resume_job": job,
                },
                artifacts=[path],
                cost_usd=credits * USD_PER_CREDIT if isinstance(credits, (int, float)) else None,
                model=self.model_id,
            )
        except (KeyError, ValueError, OSError, RuntimeError) as exc:
            return ToolResult(success=False, error=str(exc), data={"resume_job": job} if job else {})
