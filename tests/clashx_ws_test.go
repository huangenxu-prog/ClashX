package clash

import (
	"context"
	"crypto/rand"
	"encoding/base64"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strconv"
	"testing"
	"time"

	"github.com/ProjectClash/Clash/adapter"
	IN "github.com/ProjectClash/Clash/listener/inbound"
	"github.com/coder/websocket"
)

// Exchange actual encrypted SS traffic over an RFC 6455 loopback bridge.
// This isolates plugin framing from public endpoint availability.
func TestClashXShadowsocksWebSocket(t *testing.T) {
	secret := make([]byte, 24)
	if _, err := rand.Read(secret); err != nil {
		t.Fatal(err)
	}
	password := base64.StdEncoding.EncodeToString(secret)
	port := strconv.Itoa(reserveControlledTCPPort(t))
	inbound, err := IN.NewShadowSocks(&IN.ShadowSocksOption{
		BaseOption: IN.BaseOption{NameStr: "loopback", Listen: "127.0.0.1", Port: port},
		Password:   password, Cipher: "aes-128-gcm",
	})
	if err != nil {
		t.Fatal(err)
	}
	if err := inbound.Listen(&controlledReferenceTunnel{}); err != nil {
		t.Fatal(err)
	}
	defer inbound.Close()

	bridge := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/clashx" {
			http.NotFound(w, r)
			return
		}
		ws, err := websocket.Accept(w, r, nil)
		if err != nil {
			return
		}
		stream := websocket.NetConn(r.Context(), ws, websocket.MessageBinary)
		defer stream.Close()
		plain, err := net.DialTimeout("tcp", net.JoinHostPort("127.0.0.1", port), time.Second)
		if err != nil {
			return
		}
		defer plain.Close()
		go func() { _, _ = io.Copy(plain, stream); _ = plain.Close() }()
		_, _ = io.Copy(stream, plain)
	}))
	defer bridge.Close()
	proxy, err := adapter.ParseProxy(map[string]any{
		"name": "loopback", "type": "ss", "server": "127.0.0.1", "port": bridge.Listener.Addr().(*net.TCPAddr).Port,
		"password": password, "cipher": "aes-128-gcm", "plugin": "v2ray-plugin",
		"plugin-opts": map[string]any{"mode": "websocket", "host": "localhost", "path": "/clashx", "mux": false},
	})
	if err != nil {
		t.Fatal(err)
	}
	defer proxy.Close()
	reached := make(chan struct{}, 1)
	destination := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		select {
		case reached <- struct{}{}:
		default:
		}
		w.WriteHeader(http.StatusNoContent)
	}))
	defer destination.Close()
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	defer cancel()
	if _, err := proxy.URLTest(ctx, destination.URL, nil); err != nil {
		t.Fatal(err)
	}
	select {
	case <-reached:
	default:
		t.Fatal("destination never received a request")
	}
}
