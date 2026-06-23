package main

import (
	"fmt"
	"net/url"
)

func BuildGitHubURL(intent SearchIntent) string {

	query := fmt.Sprintf(
		"%s+language:%s+stars:>=%d",
		url.QueryEscape(intent.Topic),
		intent.Language,
		intent.MinStars,
	)

	return fmt.Sprintf(
		"https://api.github.com/search/repositories?q=%s&sort=%s&order=desc",
		query,
		intent.Sort,
	)
}
