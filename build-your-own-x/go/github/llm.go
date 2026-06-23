package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"strings"
)

type OllamaRequest struct {
	Model  string `json:"model"`
	Prompt string `json:"prompt"`
	Stream bool   `json:"stream"`
	Format string `json:"format"`
}

type OllamaResponse struct {
	Response string `json:"response"`
}

func GetSearchIntent(userQuery string) (SearchIntent, error) {
	prompt := `
	You are an API query parser.

	Return ONLY JSON.

	Schema:

	{
	"action":"github_search",
	"topic":"string",
	"language":"string",
	"min_stars":number,
	"sort":"stars"
	}

	Examples:

	User: Find vector databases in Go

	{
	"action":"github_search",
	"topic":"vector database",
	"language":"go",
	"min_stars":1000,
	"sort":"stars"
	}

	User: Show me popular machine learning repositories

	{
	"action":"github_search",
	"topic":"machine learning",
	"language":"go",
	"min_stars":1000,
	"sort":"stars"
	}

	User Query:
` + userQuery

	request := OllamaRequest{
		Model:  "llama3.2:1b",
		Prompt: prompt,
		Stream: false,
		Format: "json",
	}

	payload, err := json.Marshal(request)
	if err != nil {
		return SearchIntent{}, err
	}

	response, err := http.Post(
		"http://localhost:11434/api/generate",
		"application/json",
		bytes.NewBuffer(payload),
	)
	if err != nil {
		return SearchIntent{}, err
	}

	defer response.Body.Close()

	body, err := io.ReadAll(response.Body)
	if err != nil {
		return SearchIntent{}, err
	}

	var ollamaResp OllamaResponse
	err = json.Unmarshal(body, &ollamaResp)
	if err != nil {
		return SearchIntent{}, err
	}

	var intent SearchIntent
	err = json.Unmarshal(
		[]byte(strings.TrimSpace(ollamaResp.Response)),
		&intent,
	)

	if err != nil {
		return SearchIntent{},
			fmt.Errorf(
				"invalid LLM output:\n%s",
				ollamaResp.Response,
			)
	}

	return intent, nil

}
