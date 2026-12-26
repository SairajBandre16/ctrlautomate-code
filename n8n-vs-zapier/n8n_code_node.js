// Runs once for all items: normalise emails and split full names
return $input.all().map((item) => {
  const [firstName, ...rest] = item.json.name.trim().split(" ");
  return {
    json: {
      email: item.json.email.trim().toLowerCase(),
      firstName,
      lastName: rest.join(" "),
      signedUpAt: new Date().toISOString(),
    },
  };
});
