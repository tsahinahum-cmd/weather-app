{{/*
=============================================================================
helm/weather-app/templates/_helpers.tpl
=============================================================================
Reusable template helpers for the weather-app Helm chart.
These are named templates (partials) that can be called with 'include'.
=============================================================================
*/}}

{{/*
Expand the name of the chart.
Truncated to 63 characters because Kubernetes names must be ≤ 63 chars.
*/}}
{{- define "weather-app.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully-qualified app name.
If a release name already contains the chart name, the chart name is omitted
to avoid names like "weather-app-weather-app".
*/}}
{{- define "weather-app.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart label (used in the 'helm.sh/chart' label).
*/}}
{{- define "weather-app.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels applied to all resources.
*/}}
{{- define "weather-app.labels" -}}
helm.sh/chart: {{ include "weather-app.chart" . }}
{{ include "weather-app.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels used to match pods to services/jobs.
*/}}
{{- define "weather-app.selectorLabels" -}}
app.kubernetes.io/name: {{ include "weather-app.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
