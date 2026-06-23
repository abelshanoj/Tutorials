package main

import (
	"bufio"
	"fmt"
	"log"
	"os"
	"strings"
)

func main() {

	reader := bufio.NewReader(os.Stdin)

	fmt.Print("Search GitHub > ")

	query, err := reader.ReadString('\n')
	if err != nil {
		log.Fatal(err)
	}

	query = strings.TrimSpace(query)

	intent, err := GetSearchIntent(query)
	if err != nil {
		log.Fatal(err)
	}

	fmt.Println("Intent:")
	fmt.Printf("%+v\n\n", intent)

	url := BuildGitHubURL(intent)

	fmt.Println("GitHub Query:")
	fmt.Println(url)
	fmt.Println()

	data, err := FetchRepositories(url)
	if err != nil {
		log.Fatal(err)
	}

	printData(data)
}
