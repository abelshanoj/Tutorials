package main

type SearchIntent struct {
	Action   string `json:"action"`
	Topic    string `json:"topic"`
	Language string `json:"language"`
	MinStars int    `json:"min_stars"`
	Sort     string `json:"sort"`
}
