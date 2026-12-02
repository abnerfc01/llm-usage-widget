// json_cmd.go — comando `json` (somente leitura) do LLM Usage Widget.
//
// Este arquivo é NOSSO e é o único código versionado aqui. Ele NÃO contém código
// do projeto shyim/agm (que não tem licença). É copiado para cmd/ do clone do agm
// (commit fixo) por scripts/build_agm.ps1 e compilado junto, como parte do
// pacote "cmd" do agm, usando apenas as funções já existentes dele.
//
// Contrato: docs/agm-integracao.md.
package cmd

import (
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"os"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"

	"github.com/shyim/agm/internal/aliases"
	"github.com/shyim/agm/internal/api"
	"github.com/shyim/agm/internal/db"
	"github.com/spf13/cobra"
)

var jsonAccountFlag string

func init() {
	jsonCmd.Flags().StringVar(&jsonAccountFlag, "account", "", "Somente esta conta (e-mail exato ou alias)")
	RootCmd.AddCommand(jsonCmd)
}

type jsonModel struct {
	ID                string  `json:"id"`
	Label             string  `json:"label"`
	RemainingFraction float64 `json:"remaining_fraction"`
	UsedPercent       int     `json:"used_percent"`
	ResetAt           *string `json:"reset_at"`
}

type jsonAccount struct {
	Email  string      `json:"email"`
	Alias  *string     `json:"alias"`
	OK     bool        `json:"ok"`
	Error  *string     `json:"error"`
	Models []jsonModel `json:"models"`
}

type jsonOutput struct {
	Schema      int           `json:"schema"`
	GeneratedAt string        `json:"generated_at"`
	Accounts    []jsonAccount `json:"accounts"`
}

var jsonCmd = &cobra.Command{
	Use:   "json [--account <email|alias>]",
	Short: "Cotas por modelo em JSON (somente leitura; usado pelo LLM Usage Widget)",
	Args:  cobra.NoArgs,
	RunE: func(cmd *cobra.Command, args []string) error {
		accounts, err := db.ListAccounts()
		if err != nil {
			return err // falha geral: código != 0
		}

		// email (minúsculo) -> alias
		aliasByEmail := map[string]string{}
		aliasNames := make([]string, 0)
		am := aliases.Load()
		for name := range am {
			aliasNames = append(aliasNames, name)
		}
		sort.Strings(aliasNames) // determinístico se houver 2 aliases p/ o mesmo e-mail
		for _, name := range aliasNames {
			k := strings.ToLower(am[name])
			if _, ok := aliasByEmail[k]; !ok {
				aliasByEmail[k] = name
			}
		}

		selected := make([]*db.Account, 0, len(accounts))
		if jsonAccountFlag == "" {
			for i := range accounts {
				selected = append(selected, &accounts[i])
			}
		} else {
			want := strings.TrimSpace(jsonAccountFlag)
			if resolved := aliases.Resolve(want); resolved != "" {
				want = resolved
			}
			for i := range accounts {
				if strings.EqualFold(accounts[i].Email, want) {
					selected = append(selected, &accounts[i])
					break
				}
			}
		}

		out := jsonOutput{
			Schema:      1,
			GeneratedAt: time.Now().UTC().Format(time.RFC3339),
			Accounts:    []jsonAccount{},
		}
		if jsonAccountFlag != "" && len(selected) == 0 {
			code := "not_found"
			out.Accounts = append(out.Accounts, jsonAccount{
				Email: jsonAccountFlag, OK: false, Error: &code, Models: []jsonModel{},
			})
		}
		for _, acc := range selected {
			ja := jsonAccount{Email: acc.Email, Models: []jsonModel{}}
			if a, ok := aliasByEmail[strings.ToLower(acc.Email)]; ok {
				a := a
				ja.Alias = &a
			}
			models, code := jsonQuotaFor(acc)
			if code != "" {
				ja.Error = &code
				// Diagnóstico curto, sem segredos (apenas e-mail e código).
				fmt.Fprintf(os.Stderr, "agm json: %s: %s\n", acc.Email, code)
			} else {
				ja.OK = true
				ja.Models = models
			}
			out.Accounts = append(out.Accounts, ja)
		}

		enc := json.NewEncoder(os.Stdout)
		enc.SetEscapeHTML(false)
		return enc.Encode(out)
	},
}

// jsonQuotaFor devolve as cotas da conta ou um código de erro do contrato.
// Reaproveita api.ValidateAccount (renova o access token se expirado e o
// persiste no banco do agm — comportamento aceito) e api.FetchLiveQuota.
// Nunca devolve nem imprime o texto dos erros de terceiros (podem conter corpo
// de resposta): apenas o código classificado.
func jsonQuotaFor(acc *db.Account) ([]jsonModel, string) {
	if acc.Token == nil || acc.Token.RefreshToken == "" {
		return nil, "auth_expired"
	}
	if db.IsTokenExpired(acc.Token) {
		if _, _, err := api.ValidateAccount(acc); err != nil {
			return nil, jsonClassify(err, true)
		}
	}
	q, err := api.FetchLiveQuota(acc.Token.AccessToken)
	if err != nil {
		return nil, jsonClassify(err, false)
	}
	if q == nil || len(q.Models) == 0 {
		return nil, "invalid_response"
	}
	ids := make([]string, 0, len(q.Models))
	for id := range q.Models {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	models := make([]jsonModel, 0, len(ids))
	for _, raw := range ids {
		m := q.Models[raw]
		id := strings.TrimPrefix(raw, "cloudaicompanion.googleapis.com/")
		// O agm guarda a fração como percentual inteiro (int(fração*100)).
		frac := float64(m.Percentage) / 100
		if frac < 0 {
			frac = 0
		}
		if frac > 1 {
			frac = 1
		}
		used := int(((1-frac)*100)+0.5)
		if used < 0 {
			used = 0
		}
		if used > 100 {
			used = 100
		}
		var reset *string
		if t, err := time.Parse(time.RFC3339, m.ResetTime); err == nil {
			s := t.UTC().Format(time.RFC3339)
			reset = &s
		}
		models = append(models, jsonModel{
			ID: id, Label: jsonPrettyLabel(id), RemainingFraction: frac, UsedPercent: used, ResetAt: reset,
		})
	}
	return models, ""
}

var jsonStatusRe = regexp.MustCompile(`\((\d{3})\)`)

func jsonClassify(err error, refreshing bool) string {
	var ne net.Error
	if errors.As(err, &ne) {
		if ne.Timeout() {
			return "timeout"
		}
		return "network"
	}
	msg := err.Error()
	if m := jsonStatusRe.FindStringSubmatch(msg); m != nil {
		st, _ := strconv.Atoi(m[1])
		switch {
		case st == 401 || st == 403:
			return "auth_expired"
		case refreshing && (st == 400):
			return "auth_expired" // invalid_grant: refresh token revogado/expirado
		case st == 429 || st >= 500:
			return "provider_unavailable"
		default:
			return "invalid_response"
		}
	}
	var se *json.SyntaxError
	var ue *json.UnmarshalTypeError
	if errors.As(err, &se) || errors.As(err, &ue) {
		return "invalid_response"
	}
	if strings.Contains(strings.ToLower(msg), "timeout") {
		return "timeout"
	}
	return "invalid_response"
}

func jsonPrettyLabel(id string) string {
	words := strings.FieldsFunc(id, func(r rune) bool { return r == '-' || r == '_' || r == ' ' })
	for i, w := range words {
		if w == "" {
			continue
		}
		words[i] = strings.ToUpper(w[:1]) + w[1:]
	}
	if len(words) == 0 {
		return id
	}
	return strings.Join(words, " ")
}
