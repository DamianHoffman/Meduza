package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
)

func post(body string) *httptest.ResponseRecorder {
	req := httptest.NewRequest(http.MethodPost, "/tts", strings.NewReader(body))
	rec := httptest.NewRecorder()
	ttsHandler(rec, req)
	return rec
}

func TestVoiceIDValidation(t *testing.T) {
	valid := []string{defaultVoiceID, "abc123", strings.Repeat("a", 64)}
	invalid := []string{"", "../user", "foo/bar", "foo%0d%0aX-Evil:1", "a b", "voice\x00id", strings.Repeat("a", 65)}
	for _, id := range valid {
		if !isValidVoiceID(id) {
			t.Errorf("expected %q to be accepted", id)
		}
	}
	for _, id := range invalid {
		if isValidVoiceID(id) {
			t.Errorf("expected %q to be rejected", id)
		}
	}
}

func TestBadRequestsAreRejected(t *testing.T) {
	t.Setenv("ELEVENLABS_API_KEY", "test-key")
	cases := []struct {
		name string
		body string
		want int
	}{
		{"invalid JSON", "not json", http.StatusBadRequest},
		{"missing text", `{}`, http.StatusBadRequest},
		{"text too long", `{"text":"` + strings.Repeat("a", maxTextLength+1) + `"}`, http.StatusBadRequest},
		{"path traversal in voice_id", `{"text":"hi","voice_id":"../user"}`, http.StatusBadRequest},
		{"slash in voice_id", `{"text":"hi","voice_id":"foo/bar"}`, http.StatusBadRequest},
		{"encoded CRLF in voice_id", `{"text":"hi","voice_id":"foo%0d%0aX-Evil:1"}`, http.StatusBadRequest},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			if got := post(c.body).Code; got != c.want {
				t.Errorf("status = %d, want %d", got, c.want)
			}
		})
	}
}

func TestOnlyPostIsAllowed(t *testing.T) {
	rec := httptest.NewRecorder()
	ttsHandler(rec, httptest.NewRequest(http.MethodGet, "/tts", nil))
	if rec.Code != http.StatusMethodNotAllowed {
		t.Errorf("status = %d, want 405", rec.Code)
	}
}

func TestMissingAPIKeyIs503(t *testing.T) {
	t.Setenv("ELEVENLABS_API_KEY", "")
	if got := post(`{"text":"hello"}`).Code; got != http.StatusServiceUnavailable {
		t.Errorf("status = %d, want 503", got)
	}
}

func TestRequestToElevenLabsIsWellFormed(t *testing.T) {
	var gotPath, gotKey string
	var gotBody map[string]any
	upstream := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		gotPath = r.URL.Path
		gotKey = r.Header.Get("xi-api-key")
		_ = json.NewDecoder(r.Body).Decode(&gotBody)
		w.Header().Set("Content-Type", "audio/mpeg")
		_, _ = w.Write([]byte("FAKE-MP3"))
	}))
	defer upstream.Close()
	t.Setenv("ELEVENLABS_BASE_URL", upstream.URL)
	t.Setenv("ELEVENLABS_API_KEY", "secret-key")
	t.Setenv("ELEVENLABS_VOICE_ID", "")

	rec := post(`{"text":"Hello there"}`)

	if rec.Code != http.StatusOK || rec.Header().Get("Content-Type") != "audio/mpeg" || rec.Body.String() != "FAKE-MP3" {
		t.Fatalf("unexpected response: %d %q %q", rec.Code, rec.Header().Get("Content-Type"), rec.Body.String())
	}
	if gotPath != "/v1/text-to-speech/"+defaultVoiceID {
		t.Errorf("path = %q", gotPath)
	}
	if gotKey != "secret-key" {
		t.Errorf("xi-api-key header = %q", gotKey)
	}
	if gotBody["text"] != "Hello there" || gotBody["model_id"] != modelID {
		t.Errorf("body = %v", gotBody)
	}
}

func TestUpstreamRejectionBecomesBadGateway(t *testing.T) {
	upstream := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Error(w, `{"detail":"invalid key"}`, http.StatusUnauthorized)
	}))
	defer upstream.Close()
	t.Setenv("ELEVENLABS_BASE_URL", upstream.URL)
	t.Setenv("ELEVENLABS_API_KEY", "wrong-key")
	if got := post(`{"text":"hello"}`).Code; got != http.StatusBadGateway {
		t.Errorf("status = %d, want 502", got)
	}
}

func TestUnreachableUpstreamBecomesBadGateway(t *testing.T) {
	t.Setenv("ELEVENLABS_BASE_URL", "http://127.0.0.1:1")
	t.Setenv("ELEVENLABS_API_KEY", "key")
	if got := post(`{"text":"hello"}`).Code; got != http.StatusBadGateway {
		t.Errorf("status = %d, want 502", got)
	}
}

func TestHealthReportsWhetherAKeyIsSet(t *testing.T) {
	t.Setenv("ELEVENLABS_API_KEY", "key")
	rec := httptest.NewRecorder()
	healthHandler(rec, httptest.NewRequest(http.MethodGet, "/health", nil))
	var body map[string]any
	if err := json.NewDecoder(rec.Body).Decode(&body); err != nil {
		t.Fatal(err)
	}
	if body["status"] != "ok" || body["elevenlabs_key_set"] != true {
		t.Errorf("body = %v", body)
	}
}

func TestDotEnvLoadsValuesButNeverOverridesRealEnvironment(t *testing.T) {
	dir := t.TempDir()
	path := dir + "/.env"
	content := "# comment\n\nMEDUZA_TEST_NEW=from-file\nMEDUZA_TEST_KEPT=from-file\n"
	if err := os.WriteFile(path, []byte(content), 0o600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("MEDUZA_TEST_KEPT", "already-set")
	t.Cleanup(func() { os.Unsetenv("MEDUZA_TEST_NEW") })

	loadDotEnv(path)

	if os.Getenv("MEDUZA_TEST_NEW") != "from-file" {
		t.Error("value from .env was not loaded")
	}
	if os.Getenv("MEDUZA_TEST_KEPT") != "already-set" {
		t.Error(".env overrode an environment variable that was already set")
	}
}
