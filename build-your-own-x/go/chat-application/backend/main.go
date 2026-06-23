package main

import (
	"fmt"
	"log"
	"net/http"

	"github.com/gorilla/websocket"
)

var upgrader = websocket.Upgrader{
	ReadBufferSize:  1024,
	WriteBufferSize: 1024,
	CheckOrigin:     func(r *http.Request) bool { return true },
}

func reader(conn *websocket.Conn) {
	var msg string
	for {
		message, p, err := conn.ReadMessage()
		if err != nil {
			log.Println(err)
			return
		}
		fmt.Println("Client: ", string(p))
		fmt.Print("Enter text here: ")
		fmt.Scanln(&msg)

		if err := conn.WriteMessage(, msg); err != nil {
			log.Println(err)
			return
		}
	}
}

func serveWS(w http.ResponseWriter, r *http.Request) {
	ws, err := upgrader.Upgrade(w, r, nil)
	if err != nil {
		fmt.Println(err)
	}
	reader(ws)
}

func setupRoutes() {
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprintf(w, "Hello from server!")
	})
	http.HandleFunc("/ws", serveWS)
}
func main() {
	setupRoutes()
	http.ListenAndServe(":8080", nil)
}
